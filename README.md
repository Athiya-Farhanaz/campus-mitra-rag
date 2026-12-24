# 🤖 MitraRAG — AI College Assistant

A production-ready, college-neutral Retrieval-Augmented Generation (RAG) & OCR chatbot platform (powered by **FAISS + Hybrid Search + Google Gemini LLM + Flask + Next.js**), currently configured with live data from **[CMR Technical Campus (CMRTC)](https://cmrtc.ac.in/)** (EAPCET Code: **CMRG**, Kandlakoya, Hyderabad).

---

## ✨ Key Features

- **Multi-Source A-to-Z RAG Ingestion**
  - Full-site WordPress collector ([Backend/scraper_full.py](Backend/scraper_full.py)) — **all 395 published pages + 32 posts** (`1,023` chunks) plus a **complete directory of 3,563 official CMRTC PDF URLs** (`42` topic-grouped entries)
  - HTML crawler fallback ([Backend/scraper.py](Backend/scraper.py))
  - PDF circular ingestor with **automatic offline RapidOCR** ([Backend/pdf_ingest.py](Backend/pdf_ingest.py)) — **3,440 full-text & OCR chunks** across **80+ official PDFs** (**54 previously unreadable scanned PDFs** OCR'd: Jan 2027 exam fee notices, 2026–27 exam timetables, 2020–26 placement reports, syllabus feedback reports, R25 Data Science II-year syllabus, 2025–27 bus routes, and R25/R22/R20/R19 regulations & syllabi)
  - Curated verified FAQs (`cmrtc_curated.json`) merged cleanly via [Backend/json/build_kb.py](Backend/json/build_kb.py) (**4,530 total entries**)
- **Hybrid Retrieval & Grounded LLM**
  - **FAISS + `sentence-transformers/all-MiniLM-L6-v2`** dense semantic search with automatic **TF-IDF + keyword boost** fallback
  - Optional **Google Gemini LLM** generation via `.env` (works cleanly out of the box even without an API key)
  - Source URL citations on every RAG response
- **Executive Next.js 14 Frontend (Mitra)**
  - CMRTC brand palette (Navy, Maroon, Gold) with verified institutional metrics (NIRF 201–300 Band 2025, 5,500+ students, 5,200+ placements, ₹44 LPA highest package)
  - Interactive **Try Asking Mitra** cards, **Ctrl+K** shortcut, **Esc** to close/exit fullscreen
  - **Persistent chat history** (`localStorage`), **Copy reply**, **👍 / 👎 Feedback** buttons logged to `/feedback`
  - **Voice input** (`en-IN`), **R25/R22 Syllabus Selector**, **Events & Clubs dropdowns**, and **6 Quick-Action Tiles**
- **Production & Testing Ready**
  - Automated `pytest` test suite ([Backend/tests/test_api.py](Backend/tests/test_api.py))
  - One-click Windows launcher ([start.ps1](start.ps1))
  - `Dockerfile`s, [docker-compose.yml](docker-compose.yml), and [render.yaml](render.yaml) deployment config
  - Patched `next@14.2.35` & zero hardcoded secrets

---

## 📁 Project Structure

```text
cmrtc_chatbot/
├── start.ps1                    # One-click Windows launcher (backend + frontend)
├── docker-compose.yml           # Local full-stack Docker setup
├── render.yaml                  # Render.com backend deployment blueprint
├── Backend/
│   ├── main.py                  # Flask RAG API
│   ├── scraper.py               # Crawls https://cmrtc.ac.in/ -> json/cmrtc_scraped.json
│   ├── pdf_ingest.py            # Extracts PDFs from Backend/pdfs/ -> json/cmrtc_pdfs.json
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── .env.example
│   ├── json/
│   │   ├── cmrtc_curated.json
│   │   ├── cmrtc_scraped.json
│   │   ├── cmrtc.json           # Final merged RAG knowledge base (107 entries)
│   │   └── build_kb.py
│   ├── Supabase/schema.sql      # Optional query & feedback analytics schema
│   └── tests/test_api.py        # Automated pytest suite
└── Frontend/
    ├── Dockerfile
    ├── package.json             # Next.js 14.2.35 + React 18 + Tailwind + Lucide
    ├── .env.example
    └── src/
        ├── pages/index.tsx      # CMRTC portal landing page + live demo cards
        ├── components/          # Mitra widget, SyllabusFlow, Dropdowns, MessageText
        ├── data/cmrtcLinks.ts   # Single source of truth for CMRTC links/contacts
        └── services/api.ts      # Typed REST client
```

---

## 🚀 Quick Start

### Option A: One-Click (Windows PowerShell)
```powershell
.\start.ps1
```

### Option B: Manual Setup

**1. Backend**
```powershell
cd Backend
copy .env.example .env
# Optional: set GEMINI_API_KEY in .env and run: pip install -r requirements.txt
python main.py
```

**2. Frontend**
```powershell
cd Frontend
npm install
npm run dev
```

Open **http://localhost:3000** and press **Ctrl+K** or click **Ask Mitra**!

### Option C: Docker Compose
```powershell
docker compose up --build
```

---

## 🔄 Refreshing the Knowledge Base (Website + PDFs)

```powershell
cd Backend
python scraper_full.py     # Collect ALL pages, posts, PDF link directory & priority PDFs
python pdf_ingest.py       # Extract text from PDFs in Backend/pdfs/
python json/build_kb.py    # Rebuild json/cmrtc.json
```

---

## 🧪 Running Tests

```powershell
pytest Backend/tests/test_api.py -v
```

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health status, doc count, retriever mode, LLM status |
| `POST` | `/search` | Body: `{"query": "..."}` → `generated_response`, `sources`, `mode` |
| `POST` | `/feedback` | Body: `{"query", "response", "rating": "up"|"down"}` |
| `GET` | `/stats` | Document count by category, queries served, feedback counts |
| `POST` | `/get-attendance` | Body: `{"rollNumber": "..."}` → BeeS ERP link |
| `POST` | `/admin/add-faq` | Add/update FAQ (requires `ADMIN_PASSWORD` in `.env`) |
