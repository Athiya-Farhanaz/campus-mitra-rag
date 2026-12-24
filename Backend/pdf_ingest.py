"""
PDF Circular / Document Ingestor with Automatic OCR Fallback
Extracts text chunks from ALL PDFs in Backend/pdfs/ using PyMuPDF (fitz).
For scanned image-only PDFs (where text extraction yields < 60 chars), it
automatically runs offline OCR via RapidOCR (if installed) to extract exam
timetables, exam fee notifications, and circulars!

Writes Backend/json/cmrtc_pdfs.json (merged automatically by json/build_kb.py).
Run: python pdf_ingest.py
"""

from __future__ import annotations

import json
import os
import re
from typing import Dict, List

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PDF_DIR = os.path.join(BASE_DIR, "pdfs")
OUTPUT_PATH = os.path.join(BASE_DIR, "json", "cmrtc_pdfs.json")
MAX_OCR_PAGES = 2  # Exam fee notices & timetables are typically 1-2 pages
OCR_DPI = 120


def chunk_text(text: str, max_chars: int = 950, overlap: int = 120) -> List[str]:
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not text:
        return []

    chunks: List[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + max_chars)
        chunk = text[start:end].strip()
        if len(chunk) >= 50:
            chunks.append(chunk)
        if end == len(text):
            break
        start = max(start + 1, end - overlap)
    return chunks


def build_ocr_engine():
    try:
        from rapidocr_onnxruntime import RapidOCR

        engine = RapidOCR()
        print("RapidOCR engine ready for scanned image-only PDFs.")
        return engine
    except Exception as exc:
        print(f"OCR disabled (rapidocr_onnxruntime unavailable: {exc})")
        return None


def ocr_pdf_pages(doc, engine, max_pages: int = MAX_OCR_PAGES) -> str:
    if engine is None:
        return ""
    texts: List[str] = []
    num_pages = min(len(doc), max_pages)
    for page_idx in range(num_pages):
        try:
            pix = doc[page_idx].get_pixmap(dpi=OCR_DPI)
            img_bytes = pix.tobytes("png")
            result, _ = engine(img_bytes)
            if result:
                lines = [item[1].strip() for item in result if len(item) >= 2 and item[1].strip()]
                if lines:
                    texts.append(f"[Page {page_idx + 1}]\n" + "\n".join(lines))
        except Exception as exc:
            print(f"    [OCR WARN] page {page_idx + 1}: {exc}")
    return "\n\n".join(texts)


def ingest_pdfs() -> List[Dict[str, str]]:
    os.makedirs(PDF_DIR, exist_ok=True)
    pdf_files = sorted(f for f in os.listdir(PDF_DIR) if f.lower().endswith(".pdf"))
    if not pdf_files:
        print(f"No PDF files found in {PDF_DIR}. Place CMRTC PDFs there and re-run.")
        return []

    import fitz  # PyMuPDF

    # Lazy-init OCR only if we encounter a scanned PDF
    ocr_engine = None
    ocr_checked = False
    ocr_files = 0

    entries: List[Dict[str, str]] = []
    for filename in pdf_files:
        filepath = os.path.join(PDF_DIR, filename)
        label = os.path.splitext(filename)[0].replace("_", " ").replace("-", " ").title()
        try:
            doc = fitz.open(filepath)
        except Exception as exc:
            print(f"  [SKIP BAD PDF] {filename}: {exc}")
            continue

        full_text_parts = []
        for page in doc:
            page_text = page.get_text("text").strip()
            if page_text:
                full_text_parts.append(page_text)
        combined = "\n\n".join(full_text_parts).strip()

        used_ocr = False
        if len(combined) < 60:
            # Skip duplicate "-1.pdf" copies when base file already exists
            if filename.endswith("-1.pdf") and os.path.exists(
                os.path.join(PDF_DIR, filename[:-6] + ".pdf")
            ):
                doc.close()
                print(f"  [SKIP DUP] {filename}", flush=True)
                continue
            if not ocr_checked:
                ocr_engine = build_ocr_engine()
                ocr_checked = True
            if ocr_engine is not None:
                ocr_text = ocr_pdf_pages(doc, ocr_engine, MAX_OCR_PAGES)
                if len(ocr_text.strip()) >= 40:
                    combined = ocr_text
                    used_ocr = True
                    ocr_files += 1

        doc.close()

        chunks = chunk_text(combined)
        for idx, chunk in enumerate(chunks, start=1):
            entries.append({
                "title": f"{label} (Part {idx})" if len(chunks) > 1 else label,
                "text": chunk,
                "source": f"pdf://{filename}",
                "category": "pdf-ocr" if used_ocr else "pdf",
            })
        tag = "OCR" if used_ocr else "PDF"
        print(f"  [{tag}] {filename} -> {len(chunks)} chunks", flush=True)

    print(f"OCR extracted text from {ocr_files} previously unreadable scanned PDF(s).")
    return entries


def main() -> None:
    entries = ingest_pdfs()
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(entries)} PDF chunks to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
