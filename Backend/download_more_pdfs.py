"""
Downloads additional high-value R25/R22/R20 syllabus, placement, fee, hostel,
transport, and academic calendar PDFs listed in json/cmrtc_media_pdfs.json
(skipping already-downloaded files and giant brochures > 8 MB).

Run: python download_more_pdfs.py
"""

from __future__ import annotations

import json
import os
import re
from urllib.parse import urlparse

import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MEDIA_JSON = os.path.join(BASE_DIR, "json", "cmrtc_media_pdfs.json")
PDF_DIR = os.path.join(BASE_DIR, "pdfs")
MAX_NEW = 35
MAX_BYTES = 8 * 1024 * 1024
HEADERS = {"User-Agent": "Mozilla/5.0"}

PRIORITY_TERMS = (
    "syllabus", "regulation", "r25", "r22", "fee-structure", "tuition",
    "bus", "route", "transport", "hostel", "placement", "calendar",
    "almanac", "academic-calendar", "scholarship", "handbook", "brochure",
)


def safe_name(url: str) -> str:
    base = os.path.basename(urlparse(url).path)
    base = re.sub(r"[^a-zA-Z0-9._-]", "_", base)
    if not base.lower().endswith(".pdf"):
        stem = os.path.splitext(base)[0]
        base = f"{stem[:90]}.pdf"
    return base[:100]


def main() -> None:
    os.makedirs(PDF_DIR, exist_ok=True)
    with open(MEDIA_JSON, "r", encoding="utf-8") as f:
        entries = json.load(f)

    # Extract all unique official PDF URLs from directory entries
    urls = []
    seen = set()
    for entry in entries:
        for match in re.findall(r"https?://[^\s]+\.pdf", entry.get("text", ""), flags=re.IGNORECASE):
            u = match.strip().rstrip(".,;:")
            if u not in seen:
                seen.add(u)
                urls.append(u)

    # Prioritize syllabi, regulations, calendars, placements, fees, transport, hostel
    ranked = sorted(
        urls,
        key=lambda u: sum(1 for t in PRIORITY_TERMS if t in u.lower()),
        reverse=True,
    )

    session = requests.Session()
    session.headers.update(HEADERS)

    added = 0
    for url in ranked:
        if added >= MAX_NEW:
            break
        fname = safe_name(url)
        dest = os.path.join(PDF_DIR, fname)
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            continue
        low = url.lower()
        if not any(t in low for t in PRIORITY_TERMS):
            continue
        try:
            resp = session.get(url, timeout=20, stream=True)
            if resp.status_code != 200:
                continue
            buf = []
            total = 0
            too_big = False
            for part in resp.iter_content(65536):
                total += len(part)
                if total > MAX_BYTES:
                    too_big = True
                    break
                buf.append(part)
            if too_big or total < 2048:
                continue
            with open(dest, "wb") as f:
                for p in buf:
                    f.write(p)
            added += 1
            print(f"  [NEW {added:02d}/{MAX_NEW}] {fname} ({total // 1024} KB)")
        except requests.RequestException:
            continue

    print(f"Downloaded {added} additional high-value CMRTC PDFs into {PDF_DIR}")


if __name__ == "__main__":
    main()
