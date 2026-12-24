"""
CMRTC College Chatbot — RAG Backend (Flask + Hybrid Vector Search + Gemini LLM)

Upgraded adaptation of the College-Chatbot-RAG architecture for
CMR Technical Campus (https://cmrtc.ac.in/):
  - Dense semantic RAG via FAISS + sentence-transformers/all-MiniLM-L6-v2
    (automatically falls back to scikit-learn TF-IDF cosine similarity if
    faiss-cpu / sentence-transformers are not yet installed).
  - Hybrid retrieval (semantic + keyword overlap boost).
  - Google Gemini LLM answer generation using GEMINI_API_KEY from .env
    (automatically falls back to clean grounded RAG summary without an API key).
  - Optional Supabase query analytics logging (skipped cleanly if unconfigured).
"""

from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime, timezone
from difflib import get_close_matches
from typing import Dict, List, Optional, Tuple

import numpy as np
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("cmrtc-chatbot")

# ---------------------------------------------------------------------------
# Configuration (strictly via environment variables — no hardcoded secrets)
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KB_PATH = os.path.join(BASE_DIR, "json", "cmrtc.json")
FALLBACK_KB_PATH = os.path.join(BASE_DIR, "json", "cmrtc_curated.json")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()
SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "").strip()
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
    if origin.strip()
]
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "").strip()

# ---------------------------------------------------------------------------
# Optional Gemini Initialization (supports modern google-genai & legacy SDK)
# ---------------------------------------------------------------------------
gemini_client = None
gemini_sdk = None
if GEMINI_API_KEY:
    try:
        from google import genai as google_genai

        gemini_client = google_genai.Client(api_key=GEMINI_API_KEY)
        gemini_sdk = "google-genai"
        logger.info("Gemini LLM enabled via google-genai (model: %s).", GEMINI_MODEL)
    except Exception as exc_new:
        try:
            import google.generativeai as genai_legacy

            genai_legacy.configure(api_key=GEMINI_API_KEY)
            gemini_client = genai_legacy
            gemini_sdk = "google-generativeai"
            logger.info("Gemini LLM enabled via google-generativeai (model: %s).", GEMINI_MODEL)
        except Exception as exc_old:
            logger.warning(
                "Gemini SDK unavailable (%s / %s); using grounded RAG fallback.",
                exc_new,
                exc_old,
            )
else:
    logger.info("GEMINI_API_KEY not set; running in grounded RAG-only mode.")

# ---------------------------------------------------------------------------
# Optional Supabase Initialization
# ---------------------------------------------------------------------------
supabase_client = None
if SUPABASE_URL and SUPABASE_KEY:
    try:
        from supabase import create_client

        supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY)
        logger.info("Supabase query logging enabled.")
    except Exception as exc:
        logger.warning("Supabase unavailable (%s); continuing without DB logging.", exc)

# ---------------------------------------------------------------------------
# Load Knowledge Base
# ---------------------------------------------------------------------------
def load_knowledge_base() -> List[Dict[str, str]]:
    path = KB_PATH if os.path.exists(KB_PATH) else FALLBACK_KB_PATH
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)

    normalized: List[Dict[str, str]] = []
    for entry in raw:
        text = entry.get("text", "")
        if isinstance(text, (list, dict)):
            text = json.dumps(text, ensure_ascii=False)
        text = str(text).strip()
        if not text:
            continue
        normalized.append({
            "title": str(entry.get("title", "CMRTC Info")).strip(),
            "text": text,
            "source": str(entry.get("source", "https://cmrtc.ac.in/")).strip(),
            "category": str(entry.get("category", "general")).strip(),
        })

    logger.info("Loaded %d knowledge base entries from %s.", len(normalized), os.path.basename(path))
    return normalized


kb_data = load_knowledge_base()
combined_docs = [f"{e['title']}: {e['text']}" for e in kb_data]

# ---------------------------------------------------------------------------
# Quick Predefined Answers (instant accurate replies for common queries)
# ---------------------------------------------------------------------------
predefined_answers: Dict[str, str] = {
    "hi": "Hello! I am Mitra, your CMR Technical Campus (CMRTC) assistant. How can I help you today?",
    "hello": "Hi there! Ask me anything about CMRTC — admissions (code: CMRG), courses, syllabus, placements, fees, hostel, transport, clubs, or events.",
    "hey": "Hey! Welcome to CMRTC Assistant. What would you like to know about CMR Technical Campus?",
    "what is cmrtc full form": "CMRTC stands for CMR Technical Campus, a UGC-Autonomous engineering institution located at Kandlakoya, Medchal Road, Hyderabad.",
    "what is the eapcet code of cmrtc": "The official TG/TS EAPCET counselling code for CMR Technical Campus is **CMRG**.",
    "what is cmrg": "**CMRG** is the official TG/TS EAPCET counselling code for CMR Technical Campus (CMRTC), Kandlakoya, Hyderabad.",
    "who is the chairman of cmrtc": "The Chairman of the CMR Group of Institutions (including CMRTC) is **Sri. Ch. Gopal Reddy**.",
    "who is the director of cmrtc": "The Director of CMR Technical Campus (CMRTC) is **Dr. A. Raji Reddy**.",
    "where is cmrtc located": "CMR Technical Campus is located at Kandlakoya (V), Medchal Road, near Nehru ORR Exit No. 6, Hyderabad – 501401, Telangana.",
    "what is the minimum attendance required at cmrtc": "The minimum attendance required at CMRTC is **75%** aggregate per semester to be eligible for end-semester examinations (per JNTUH / UGC Autonomous rules).",
    "what is the contact number of cmrtc": (
        "CMRTC official contact details:\n"
        "- Admissions / General: +91-9100760559, +91-9100470559, +91-9247033441\n"
        "- MBA Admissions: +91-9246848418\n"
        "- Emails: admissions@cmrtc.ac.in | info@cmrtc.ac.in"
    ),
}

# ---------------------------------------------------------------------------
# Retrieval Index (FAISS+MiniLM -> FAISS+LSI/SVD -> TF-IDF hybrid fallback)
# ---------------------------------------------------------------------------
embedding_model = None
faiss_index = None
svd_model = None
predefined_embeddings = None
predefined_questions = list(predefined_answers.keys())
retrieval_mode = "tfidf"

tfidf_vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
tfidf_matrix = tfidf_vectorizer.fit_transform(combined_docs)

CACHE_DIR = os.path.join(BASE_DIR, "cache")
FAISS_CACHE_PATH = os.path.join(CACHE_DIR, "cmrtc.faiss")
FAISS_META_PATH = os.path.join(CACHE_DIR, "cmrtc_meta.json")
ENABLE_MINILM_DOWNLOAD = os.getenv("ENABLE_MINILM_DOWNLOAD", "0").strip() == "1"

# Tier 1: FAISS + SentenceTransformer (all-MiniLM-L6-v2)
# Only import torch/sentence_transformers if explicitly enabled or model weights are cached locally
def _has_cached_minilm() -> bool:
    hf_home = os.getenv("HF_HOME") or os.path.join(os.path.expanduser("~"), ".cache", "huggingface")
    model_dir = os.path.join(hf_home, "hub", "models--sentence-transformers--all-MiniLM-L6-v2", "snapshots")
    if not os.path.isdir(model_dir):
        return False
    for root, _, files in os.walk(model_dir):
        if "model.safetensors" in files or "pytorch_model.bin" in files:
            return True
    return False


if ENABLE_MINILM_DOWNLOAD or _has_cached_minilm():
    try:
        import faiss
        from sentence_transformers import SentenceTransformer

        logger.info("Initializing SentenceTransformer (all-MiniLM-L6-v2) + FAISS...")
        embedding_model = SentenceTransformer(
            "sentence-transformers/all-MiniLM-L6-v2",
            local_files_only=not ENABLE_MINILM_DOWNLOAD,
        )

        kb_sig = {
            "mode": "faiss-minilm",
            "count": len(kb_data),
            "first_title": kb_data[0]["title"] if kb_data else "",
        }
        loaded_from_cache = False
        if os.path.exists(FAISS_CACHE_PATH) and os.path.exists(FAISS_META_PATH):
            try:
                with open(FAISS_META_PATH, "r", encoding="utf-8") as f:
                    cached_meta = json.load(f)
                if cached_meta == kb_sig:
                    faiss_index = faiss.read_index(FAISS_CACHE_PATH)
                    loaded_from_cache = True
                    logger.info("Loaded cached FAISS MiniLM index (%d vectors).", faiss_index.ntotal)
            except Exception:
                loaded_from_cache = False

        if not loaded_from_cache:
            doc_embeddings = embedding_model.encode(
                combined_docs, convert_to_numpy=True, normalize_embeddings=True, batch_size=64
            ).astype("float32")
            faiss_index = faiss.IndexFlatIP(doc_embeddings.shape[1])
            faiss_index.add(doc_embeddings)
            try:
                os.makedirs(CACHE_DIR, exist_ok=True)
                faiss.write_index(faiss_index, FAISS_CACHE_PATH)
                with open(FAISS_META_PATH, "w", encoding="utf-8") as f:
                    json.dump(kb_sig, f)
                logger.info("Cached FAISS index to %s.", FAISS_CACHE_PATH)
            except Exception as cache_exc:
                logger.warning("Could not cache FAISS index: %s", cache_exc)

        predefined_embeddings = embedding_model.encode(
            predefined_questions, convert_to_numpy=True, normalize_embeddings=True
        ).astype("float32")
        retrieval_mode = "faiss-minilm"
        logger.info("FAISS MiniLM vector index ready (%d docs).", len(kb_data))
    except Exception as exc:
        logger.info("MiniLM not active locally (%s). Trying FAISS + SVD...", exc)
        embedding_model = None
        faiss_index = None
else:
    logger.info("MiniLM weights not cached locally; using fast FAISS + SVD vector search (set ENABLE_MINILM_DOWNLOAD=1 to fetch).")

# Tier 2: Instant local FAISS dense vector search using TruncatedSVD (LSI)
if faiss_index is None:
    try:
        import faiss
        from sklearn.decomposition import TruncatedSVD
        from sklearn.preprocessing import normalize

        n_components = min(256, max(16, min(tfidf_matrix.shape) - 1))
        svd_model = TruncatedSVD(n_components=n_components, random_state=42)
        dense_docs = normalize(svd_model.fit_transform(tfidf_matrix)).astype("float32")
        faiss_index = faiss.IndexFlatIP(dense_docs.shape[1])
        faiss_index.add(dense_docs)
        try:
            os.makedirs(CACHE_DIR, exist_ok=True)
            faiss.write_index(faiss_index, FAISS_CACHE_PATH)
            with open(FAISS_META_PATH, "w", encoding="utf-8") as f:
                json.dump({"mode": "faiss-svd", "count": len(kb_data), "dim": n_components}, f)
        except Exception:
            pass
        retrieval_mode = "faiss-svd"
        logger.info("FAISS SVD vector index ready (%d docs, dim=%d).", len(kb_data), n_components)
    except Exception as exc:
        logger.info("Using pure TF-IDF retriever (FAISS unavailable: %s).", exc)
        retrieval_mode = "tfidf"

# ---------------------------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------------------------
STOP_WORDS = {
    "the", "is", "are", "was", "were", "a", "an", "of", "in", "on", "at",
    "to", "for", "with", "about", "what", "when", "where", "who", "how",
    "can", "you", "me", "tell", "give", "please", "cmrtc", "college",
}


def normalize_query(query: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s\-/]", "", query.lower())).strip()


def get_predefined_answer(query: str) -> Optional[str]:
    norm = normalize_query(query)
    if norm in predefined_answers:
        return predefined_answers[norm]

    if embedding_model is not None and predefined_embeddings is not None:
        q_emb = embedding_model.encode(
            [norm], convert_to_numpy=True, normalize_embeddings=True
        ).astype("float32")
        sims = np.dot(predefined_embeddings, q_emb[0])
        best_idx = int(np.argmax(sims))
        if float(sims[best_idx]) >= 0.84:
            return predefined_answers[predefined_questions[best_idx]]

    matches = get_close_matches(norm, predefined_questions, n=1, cutoff=0.86)
    if matches:
        return predefined_answers[matches[0]]
    return None


def retrieve_relevant_docs(query: str, top_k: int = 5) -> List[Tuple[float, Dict[str, str]]]:
    norm = normalize_query(query)
    if not norm:
        return []

    scores = np.zeros(len(kb_data), dtype=np.float32)

    # 1. Semantic / Dense FAISS score + TF-IDF lexical blend
    if faiss_index is not None and embedding_model is not None:
        q_emb = embedding_model.encode(
            [norm], convert_to_numpy=True, normalize_embeddings=True
        ).astype("float32")
        sims, indices = faiss_index.search(q_emb, min(top_k * 3, len(kb_data)))
        for sim, idx in zip(sims[0], indices[0]):
            if 0 <= idx < len(kb_data):
                scores[idx] += float(sim) * 0.65
    elif faiss_index is not None and svd_model is not None:
        from sklearn.preprocessing import normalize

        q_vec = tfidf_vectorizer.transform([norm])
        q_dense = normalize(svd_model.transform(q_vec)).astype("float32")
        sims, indices = faiss_index.search(q_dense, min(top_k * 4, len(kb_data)))
        for sim, idx in zip(sims[0], indices[0]):
            if 0 <= idx < len(kb_data):
                scores[idx] += float(sim) * 0.40
        tfidf_sims = cosine_similarity(q_vec, tfidf_matrix)[0]
        scores += tfidf_sims.astype(np.float32) * 0.35
    else:
        q_vec = tfidf_vectorizer.transform([norm])
        tfidf_sims = cosine_similarity(q_vec, tfidf_matrix)[0]
        scores += tfidf_sims.astype(np.float32) * 0.70

    # 2. Keyword overlap boost + source priority weighting
    # Ensures curated FAQs & live web pages outrank dense old syllabus PDFs on general queries
    category_bonus = {
        "admissions": 0.08,
        "placements": 0.08,
        "fees": 0.08,
        "facilities": 0.06,
        "contact": 0.08,
        "leadership": 0.08,
        "clubs": 0.06,
        "events": 0.06,
        "portal": 0.06,
        "academics": 0.05,
        "about": 0.05,
        "directory": 0.05,
        "website": 0.03,
        "pdf-ocr": 0.02,
        "pdf": 0.0,
    }
    q_tokens = [t for t in norm.split() if len(t) >= 2 and t not in STOP_WORDS]
    if q_tokens:
        for i, entry in enumerate(kb_data):
            title_l = entry["title"].lower()
            text_l = entry["text"].lower()
            title_hits = sum(1 for tok in q_tokens if tok in title_l)
            text_hits = sum(1 for tok in q_tokens if tok in text_l)
            boost = (title_hits * 0.22 + text_hits * 0.12) / len(q_tokens)
            # Only apply category priority if the entry has at least some relevance
            if scores[i] > 0.05 or title_hits > 0 or text_hits > 0:
                boost += category_bonus.get(entry.get("category", "general"), 0.0)
            scores[i] += boost

    ranked_indices = np.argsort(scores)[::-1]
    results: List[Tuple[float, Dict[str, str]]] = []
    seen_texts = set()
    for idx in ranked_indices:
        score = float(scores[idx])
        if score <= 0.05:
            break
        entry = kb_data[int(idx)]
        sig = entry["text"][:120].lower()
        if sig in seen_texts:
            continue
        seen_texts.add(sig)
        results.append((score, entry))
        if len(results) >= top_k:
            break

    return results


def build_rag_fallback_answer(query: str, docs: List[Tuple[float, Dict[str, str]]]) -> str:
    if not docs:
        return (
            "I couldn't find specific information about that in my CMRTC knowledge base yet. "
            "Please check the official website at https://cmrtc.ac.in/ or contact "
            "admissions@cmrtc.ac.in (+91-9100760559)."
        )

    best_score, top_doc = docs[0]
    if best_score >= 0.45 or len(docs) == 1:
        answer = f"**{top_doc['title']}**\n\n{top_doc['text']}"
        if len(docs) > 1 and docs[1][0] >= best_score * 0.72:
            second = docs[1][1]
            answer += f"\n\n**Related — {second['title']}**\n{second['text']}"
        if top_doc.get("source"):
            answer += f"\n\nSource: {top_doc['source']}"
        return answer

    lines = [f"Here is the closest information I found for \"{query}\":\n"]
    for _, doc in docs[:3]:
        snippet = doc["text"] if len(doc["text"]) <= 380 else doc["text"][:377] + "..."
        lines.append(f"• **{doc['title']}**: {snippet}")
    lines.append("\nFor more details, visit https://cmrtc.ac.in/ or call +91-9100760559.")
    return "\n".join(lines)


def generate_response(query: str) -> Tuple[str, List[str], str]:
    # 1. Check instant predefined answers
    quick = get_predefined_answer(query)
    if quick:
        return quick, ["https://cmrtc.ac.in/"], "predefined"

    # 2. Retrieve relevant context via hybrid RAG
    docs = retrieve_relevant_docs(query, top_k=5)
    sources = list(dict.fromkeys(d["source"] for _, d in docs if d.get("source")))

    if not docs:
        return build_rag_fallback_answer(query, docs), ["https://cmrtc.ac.in/"], retrieval_mode

    context_parts = []
    total_len = 0
    for _, entry in docs:
        chunk = f"[{entry['title']}] ({entry['source']})\n{entry['text']}"
        if total_len + len(chunk) > 4500:
            break
        context_parts.append(chunk)
        total_len += len(chunk)
    context = "\n\n---\n\n".join(context_parts)

    # 3. Generate answer with Gemini LLM if configured
    if gemini_client is not None:
        prompt = (
            "You are Mitra, the friendly and accurate official AI assistant for "
            "CMR Technical Campus (CMRTC), Kandlakoya, Medchal Road, Hyderabad (https://cmrtc.ac.in/).\n"
            "Rules:\n"
            "1. Answer the user's question clearly and concisely using ONLY the provided context.\n"
            "2. Never fabricate names, fees, cutoff ranks, phone numbers, or URLs.\n"
            "3. If the context does not contain the answer, politely direct the user to "
            "https://cmrtc.ac.in/ or admissions@cmrtc.ac.in (+91-9100760559).\n"
            "4. Format lists cleanly with line breaks and bullet points when helpful.\n\n"
            f"Context:\n{context}\n\n"
            f"User Question: {query}\n"
            "Answer:"
        )
        try:
            if gemini_sdk == "google-genai":
                resp = gemini_client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=prompt,
                )
                if getattr(resp, "text", None):
                    return resp.text.strip(), sources, f"{retrieval_mode}+gemini"
            else:
                model = gemini_client.GenerativeModel(GEMINI_MODEL)
                config = gemini_client.types.GenerationConfig(
                    temperature=0.3,
                    top_p=0.9,
                    max_output_tokens=512,
                )
                resp = model.generate_content(prompt, generation_config=config)
                if getattr(resp, "text", None):
                    return resp.text.strip(), sources, f"{retrieval_mode}+gemini"
        except Exception as exc:
            logger.warning("Gemini generation failed (%s); falling back to RAG context.", exc)

    # 4. Grounded extractive fallback
    return build_rag_fallback_answer(query, docs), sources, retrieval_mode


def log_query_to_supabase(query: str, response_text: str, mode: str) -> None:
    if supabase_client is None:
        return
    try:
        supabase_client.table("user_queries").insert({
            "query": query,
            "response": response_text[:2000],
            "retrieval_mode": mode,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }).execute()
    except Exception as exc:
        logger.warning("Supabase insert skipped: %s", exc)


# Lightweight in-memory + JSONL feedback & query metrics
FEEDBACK_LOG_PATH = os.path.join(BASE_DIR, "logs", "feedback.jsonl")
metrics = {
    "queries_served": 0,
    "feedback_up": 0,
    "feedback_down": 0,
}


def record_feedback(query: str, response_text: str, rating: str, comment: str = "") -> None:
    if rating == "up":
        metrics["feedback_up"] += 1
    elif rating == "down":
        metrics["feedback_down"] += 1

    entry = {
        "query": query[:500],
        "response": response_text[:1000],
        "rating": rating,
        "comment": comment[:500],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        os.makedirs(os.path.dirname(FEEDBACK_LOG_PATH), exist_ok=True)
        with open(FEEDBACK_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception as exc:
        logger.warning("Local feedback log skipped: %s", exc)

    if supabase_client is not None:
        try:
            supabase_client.table("user_feedback").insert(entry).execute()
        except Exception as exc:
            logger.warning("Supabase feedback insert skipped: %s", exc)


# ---------------------------------------------------------------------------
# Flask App & Routes
# ---------------------------------------------------------------------------
app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": CORS_ORIGINS if CORS_ORIGINS else "*"}})


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "college": "CMR Technical Campus (CMRTC)",
        "documents": len(kb_data),
        "retrieval_mode": retrieval_mode,
        "llm_enabled": gemini_client is not None,
        "llm_model": GEMINI_MODEL if gemini_client is not None else None,
        "supabase_enabled": supabase_client is not None,
    }), 200


@app.route("/search", methods=["POST"])
def search():
    try:
        payload = request.get_json(silent=True) or {}
        query = str(payload.get("query", "")).strip()
        if not query:
            return jsonify({"error": "Query is required"}), 400

        answer, sources, mode = generate_response(query)
        metrics["queries_served"] += 1
        log_query_to_supabase(query, answer, mode)

        return jsonify({
            "generated_response": answer,
            "sources": sources,
            "mode": mode,
        }), 200
    except Exception as exc:
        logger.exception("Error handling /search")
        return jsonify({"error": f"Server error: {exc}"}), 500


@app.route("/get-attendance", methods=["POST"])
def get_attendance():
    payload = request.get_json(silent=True) or {}
    roll_number = str(payload.get("rollNumber", "")).strip()
    if not roll_number:
        return jsonify({"error": "Roll number is required"}), 400

    return jsonify({
        "message": f"Check attendance and student profile for {roll_number} on the CMRTC BeeS ERP portal:",
        "url": "https://cmrtc.ac.in/",
        "erp_url": "https://cmrtcerp.com/",
    }), 200


@app.route("/feedback", methods=["POST"])
def feedback():
    payload = request.get_json(silent=True) or {}
    query = str(payload.get("query", "")).strip()
    response_text = str(payload.get("response", "")).strip()
    rating = str(payload.get("rating", "")).strip().lower()
    comment = str(payload.get("comment", "")).strip()

    if rating not in ("up", "down"):
        return jsonify({"error": "Rating must be 'up' or 'down'."}), 400

    record_feedback(query, response_text, rating, comment)
    return jsonify({"status": "recorded", "rating": rating}), 200


@app.route("/stats", methods=["GET"])
def stats():
    categories: Dict[str, int] = {}
    for entry in kb_data:
        cat = entry.get("category", "general")
        categories[cat] = categories.get(cat, 0) + 1

    return jsonify({
        "documents": len(kb_data),
        "categories": categories,
        "retrieval_mode": retrieval_mode,
        "llm_enabled": gemini_client is not None,
        "queries_served": metrics["queries_served"],
        "feedback": {
            "up": metrics["feedback_up"],
            "down": metrics["feedback_down"],
        },
    }), 200


@app.route("/admin/add-faq", methods=["POST"])
def add_faq():
    if not ADMIN_PASSWORD:
        return jsonify({"error": "Admin endpoint disabled. Set ADMIN_PASSWORD in .env."}), 403

    payload = request.get_json(silent=True) or {}
    if payload.get("password") != ADMIN_PASSWORD:
        return jsonify({"error": "Invalid admin password"}), 401

    question = normalize_query(str(payload.get("question", "")))
    answer = str(payload.get("answer", "")).strip()
    if not question or not answer:
        return jsonify({"error": "Both 'question' and 'answer' are required"}), 400

    global predefined_questions, predefined_embeddings
    predefined_answers[question] = answer
    predefined_questions = list(predefined_answers.keys())
    if embedding_model is not None:
        predefined_embeddings = embedding_model.encode(
            predefined_questions, convert_to_numpy=True, normalize_embeddings=True
        ).astype("float32")

    return jsonify({"status": "updated", "question": question}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    logger.info("Starting CMRTC RAG Chatbot backend on http://0.0.0.0:%d", port)
    app.run(host="0.0.0.0", port=port, debug=False)
