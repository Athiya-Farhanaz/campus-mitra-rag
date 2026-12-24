"""
CMRTC Full A-to-Z Knowledge Base Collector
Fetches ALL published pages (395+) and posts (32+) directly from
https://cmrtc.ac.in/ via the public WordPress REST API, extracts clean text
chunks into json/cmrtc_scraped.json, indexes a searchable directory of ALL
official PDF links into json/cmrtc_media_pdfs.json, and downloads the highest-
priority PDF circulars (fees, bus routes, placements, calendars, timetables,
R25/R22 regulations & syllabi, scholarships, exams, NIRF/NAAC/NBA) into
Backend/pdfs/ for full-text ingestion via pdf_ingest.py.

Run: python scraper_full.py
"""

from __future__ import annotations

import html as html_lib
import json
import os
import re
import time
from html.parser import HTMLParser
from typing import Dict, List, Set, Tuple
from urllib.parse import urlparse

import requests

BASE_API = "https://cmrtc.ac.in/wp-json/wp/v2"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
}
TIMEOUT = 25
MAX_DOWNLOAD_PDFS = 40
MAX_PDF_BYTES = 6 * 1024 * 1024  # 6 MB cap per PDF

PRIORITY_KEYWORDS = [
    ("fee", 5), ("tuition", 5), ("transport", 5), ("bus", 5), ("route", 5),
    ("hostel", 5), ("placement", 5), ("calendar", 4), ("timetable", 4),
    ("time-table", 4), ("exam", 4), ("scholarship", 4), ("cutoff", 4),
    ("admission", 4), ("r25", 4), ("r22", 4), ("regulation", 3),
    ("syllabus", 3), ("nirf", 3), ("anti-ragging", 3), ("handbook", 3),
    ("brochure", 3), ("committee", 2), ("club", 2), ("event", 2),
    ("naac", 2), ("nba", 2), ("annual-report", 2), ("result", 2),
    ("circular", 2), ("notice", 2), ("research", 1), ("policy", 1),
    ("mou", 1), ("faculty", 2), ("list", 1),
]


class CleanTextParser(HTMLParser):
    SKIP_TAGS = {"script", "style", "noscript", "svg", "iframe"}
    BLOCK_TAGS = {
        "p", "div", "section", "article", "li", "h1", "h2", "h3", "h4",
        "h5", "h6", "tr", "br", "td", "th", "blockquote", "figcaption",
    }

    def __init__(self) -> None:
        super().__init__()
        self._skip = 0
        self.parts: List[str] = []
        self.links: List[Tuple[str, str]] = []
        self._cur_href: str | None = None
        self._cur_label: List[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if tag in self.SKIP_TAGS:
            self._skip += 1
        elif tag in self.BLOCK_TAGS and self._skip == 0:
            self.parts.append("\n")
        if tag == "a":
            for k, v in attrs:
                if k == "href" and v:
                    self._cur_href = v
                    self._cur_label = []

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self.SKIP_TAGS and self._skip > 0:
            self._skip -= 1
        elif tag in self.BLOCK_TAGS and self._skip == 0:
            self.parts.append("\n")
        if tag == "a" and self._cur_href:
            label = re.sub(r"\s+", " ", html_lib.unescape("".join(self._cur_label))).strip()
            self.links.append((self._cur_href, label))
            self._cur_href = None
            self._cur_label = []

    def handle_data(self, data: str) -> None:
        if self._skip == 0:
            self.parts.append(data)
        if self._cur_href is not None:
            self._cur_label.append(data)

    def get_text(self) -> str:
        raw = html_lib.unescape("".join(self.parts))
        # Remove shortcodes like [vc_row], [elementor-template], etc.
        raw = re.sub(r"\[/?[a-zA-Z0-9_]+(?:\s+[^\]]*)?\]", " ", raw)
        lines: List[str] = []
        seen_short: Set[str] = set()
        for line in raw.splitlines():
            clean = re.sub(r"\s+", " ", line).strip()
            if len(clean) < 12:
                continue
            low = clean.lower()
            if len(clean) < 80:
                if low in seen_short:
                    continue
                seen_short.add(low)
            lines.append(clean)
        return "\n".join(lines)


def html_to_text_and_links(raw_html: str) -> Tuple[str, List[Tuple[str, str]]]:
    parser = CleanTextParser()
    parser.feed(raw_html or "")
    return parser.get_text(), parser.links


def chunk_text(text: str, max_chars: int = 950, overlap: int = 120) -> List[str]:
    if not text:
        return []
    paragraphs = [p.strip() for p in text.splitlines() if p.strip()]
    chunks: List[str] = []
    cur = ""
    for para in paragraphs:
        if len(para) > max_chars:
            if cur:
                chunks.append(cur.strip())
                cur = ""
            start = 0
            while start < len(para):
                end = start + max_chars
                chunks.append(para[start:end].strip())
                if end >= len(para):
                    break
                start = max(start + 1, end - overlap)
            continue
        if len(cur) + len(para) + 1 <= max_chars:
            cur = f"{cur}\n{para}".strip() if cur else para
        else:
            if cur:
                chunks.append(cur.strip())
            cur = para
    if cur:
        chunks.append(cur.strip())
    return chunks


def score_pdf(url: str, label: str) -> int:
    text = f"{url} {label}".lower()
    score = sum(weight for kw, weight in PRIORITY_KEYWORDS if kw in text)
    # Boost newer years (2024–2027)
    for yr, bonus in [("2027", 4), ("2026", 4), ("2025", 3), ("2024", 2)]:
        if yr in text:
            score += bonus
            break
    return score


def safe_filename(url: str) -> str:
    name = os.path.basename(urlparse(url).path)
    name = re.sub(r"[^a-zA-Z0-9._-]", "_", name)
    if not name.lower().endswith(".pdf"):
        name += ".pdf"
    return name[:100]


def fetch_all_wp_items(endpoint: str) -> List[dict]:
    session = requests.Session()
    session.headers.update(HEADERS)
    items: List[dict] = []
    page = 1
    total_pages = 1
    while page <= total_pages:
        url = f"{BASE_API}/{endpoint}?per_page=100&page={page}&_fields=id,link,title,content,excerpt,slug,modified"
        resp = session.get(url, timeout=TIMEOUT)
        if resp.status_code != 200:
            print(f"  [WARN] {endpoint} page {page} -> HTTP {resp.status_code}")
            break
        if page == 1:
            total_pages = int(resp.headers.get("X-WP-TotalPages", "1"))
            print(f"Fetching {endpoint}: {resp.headers.get('X-WP-Total', '?')} items across {total_pages} API pages...")
        batch = resp.json()
        if not batch:
            break
        items.extend(batch)
        page += 1
        time.sleep(0.2)
    return items


def fetch_all_pdf_media() -> List[Dict[str, str]]:
    session = requests.Session()
    session.headers.update(HEADERS)
    pdfs: List[Dict[str, str]] = []
    page = 1
    total_pages = 1
    while page <= total_pages:
        url = (
            f"{BASE_API}/media?mime_type=application/pdf&per_page=100&page={page}"
            f"&_fields=id,title,source_url,date"
        )
        resp = session.get(url, timeout=TIMEOUT)
        if resp.status_code != 200:
            break
        if page == 1:
            total_pages = int(resp.headers.get("X-WP-TotalPages", "1"))
            print(f"Fetching PDF media index: {resp.headers.get('X-WP-Total', '?')} PDFs across {total_pages} API pages...")
        batch = resp.json()
        if not batch:
            break
        for m in batch:
            src = str(m.get("source_url", "")).strip()
            if not src.lower().endswith(".pdf"):
                continue
            raw_title = m.get("title", {}).get("rendered", "") if isinstance(m.get("title"), dict) else ""
            title = html_lib.unescape(re.sub(r"<[^>]+>", "", raw_title)).strip()
            if not title:
                title = os.path.splitext(os.path.basename(urlparse(src).path))[0].replace("-", " ").replace("_", " ")
            pdfs.append({
                "title": title,
                "url": src,
                "date": str(m.get("date", ""))[:10],
            })
        page += 1
        time.sleep(0.2)
    return pdfs


def main() -> None:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    json_dir = os.path.join(base_dir, "json")
    pdf_dir = os.path.join(base_dir, "pdfs")
    os.makedirs(json_dir, exist_ok=True)
    os.makedirs(pdf_dir, exist_ok=True)

    # 1. Fetch ALL published pages & posts from cmrtc.ac.in
    pages = fetch_all_wp_items("pages")
    posts = fetch_all_wp_items("posts")
    all_items = pages + posts
    print(f"Total WordPress items fetched: {len(all_items)} ({len(pages)} pages, {len(posts)} posts)")

    entries: List[Dict[str, str]] = []
    seen_sigs: Set[str] = set()
    discovered_pdfs: Dict[str, str] = {}

    for item in all_items:
        link = str(item.get("link", "https://cmrtc.ac.in/")).strip()
        raw_title = item.get("title", {}).get("rendered", "") if isinstance(item.get("title"), dict) else ""
        title = html_lib.unescape(re.sub(r"<[^>]+>", "", raw_title)).strip() or item.get("slug", "CMRTC Page")
        content_html = item.get("content", {}).get("rendered", "") if isinstance(item.get("content"), dict) else ""
        excerpt_html = item.get("excerpt", {}).get("rendered", "") if isinstance(item.get("excerpt"), dict) else ""

        text, links = html_to_text_and_links(f"{content_html}\n{excerpt_html}")
        pdf_lines_for_page: List[str] = []

        for href, label in links:
            if href.lower().split("?")[0].endswith(".pdf") and "cmrtc.ac.in" in href.lower():
                clean_href = href.split("?")[0].strip()
                nice_label = label or os.path.basename(urlparse(clean_href).path)
                discovered_pdfs.setdefault(clean_href, nice_label)
                if len(pdf_lines_for_page) < 25:
                    pdf_lines_for_page.append(f"- {nice_label}: {clean_href}")

        if pdf_lines_for_page and len(text) < 400:
            # Preserve link-directory pages (like Syllabus, Regulations, Placements, NIRF, Bus Routes!)
            text = (text + "\n" if text else "") + "Official Documents & Links:\n" + "\n".join(pdf_lines_for_page)

        if len(text.strip()) < 30:
            continue

        chunks = chunk_text(text)
        for idx, chunk in enumerate(chunks, start=1):
            sig = re.sub(r"\s+", " ", chunk.lower())[:200]
            if sig in seen_sigs or len(chunk) < 30:
                continue
            seen_sigs.add(sig)
            entries.append({
                "title": title if len(chunks) == 1 else f"{title} (Part {idx})",
                "text": chunk,
                "source": link,
                "category": "website",
            })

    scraped_path = os.path.join(json_dir, "cmrtc_scraped.json")
    with open(scraped_path, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(entries)} full-site text chunks to {scraped_path}")

    # 2. Fetch complete PDF media library and build searchable PDF Link Directory entries
    media_pdfs = fetch_all_pdf_media()
    for m in media_pdfs:
        discovered_pdfs.setdefault(m["url"], f"{m['title']} ({m['date']})" if m["date"] else m["title"])

    print(f"Total unique official CMRTC PDFs indexed: {len(discovered_pdfs)}")

    # Group PDF directory links into compact searchable chunks (by keyword/topic or 12 per chunk)
    sorted_pdf_items = sorted(
        discovered_pdfs.items(),
        key=lambda kv: score_pdf(kv[0], kv[1]),
        reverse=True,
    )

    dir_entries: List[Dict[str, str]] = []
    # Topic-grouped directory entries so queries like "bus routes pdf" or "fee structure pdf" find official links immediately!
    topic_buckets = {
        "Fee Structure & Tuition Documents": ("fee", "tuition", "challan"),
        "Transport & Bus Route Documents": ("bus", "route", "transport"),
        "Hostel Documents": ("hostel",),
        "Placements & Recruiters Documents": ("placement", "recruit", "package", "internship"),
        "Academic Calendars & Timetables": ("calendar", "timetable", "time-table", "almanac"),
        "R25 Regulations & Syllabus Documents": ("r25",),
        "R22 Regulations & Syllabus Documents": ("r22",),
        "R20 & R19 Regulations & Syllabus Documents": ("r20", "r19"),
        "Scholarships & Financial Aid Documents": ("scholarship", "epass"),
        "Examinations & Results Documents": ("exam", "result", "revaluation", "hall"),
        "NIRF, NAAC & NBA Accreditation Documents": ("nirf", "naac", "nba", "iqac", "aqar", "ssr"),
        "Anti-Ragging, Grievance & Policy Documents": ("anti-ragging", "ragging", "grievance", "policy", "code-of-conduct"),
        "Clubs, Events, NSS & Sports Documents": ("club", "event", "nss", "ncc", "sport", "sac", "hackathon", "fest"),
        "Admissions & Brochure Documents": ("admission", "brochure", "cutoff", "intake", "eapcet", "eamcet"),
    }

    for bucket_title, keywords in topic_buckets.items():
        matched = [
            f"- {label}: {url}"
            for url, label in sorted_pdf_items
            if any(kw in f"{url} {label}".lower() for kw in keywords)
        ]
        if matched:
            for start in range(0, min(len(matched), 60), 15):
                batch = matched[start:start + 15]
                part_no = (start // 15) + 1
                t = bucket_title if part_no == 1 else f"{bucket_title} (Part {part_no})"
                dir_entries.append({
                    "title": f"Official CMRTC PDF Links — {t}",
                    "text": "\n".join(batch),
                    "source": "https://cmrtc.ac.in/",
                    "category": "directory",
                })

    media_out = os.path.join(json_dir, "cmrtc_media_pdfs.json")
    with open(media_out, "w", encoding="utf-8") as f:
        json.dump(dir_entries, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(dir_entries)} searchable PDF directory entries to {media_out}")

    # 3. Download top priority PDFs for full-text ingestion
    session = requests.Session()
    session.headers.update(HEADERS)
    downloaded = 0
    for url, label in sorted_pdf_items:
        if downloaded >= MAX_DOWNLOAD_PDFS:
            break
        fname = safe_filename(url)
        dest = os.path.join(pdf_dir, fname)
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            downloaded += 1
            continue
        try:
            resp = session.get(url, timeout=TIMEOUT, stream=True)
            if resp.status_code != 200:
                continue
            total = 0
            buf = []
            too_big = False
            for part in resp.iter_content(65536):
                total += len(part)
                if total > MAX_PDF_BYTES:
                    too_big = True
                    break
                buf.append(part)
            if too_big or total < 1024:
                continue
            with open(dest, "wb") as f:
                for part in buf:
                    f.write(part)
            downloaded += 1
            print(f"  [PDF {downloaded:02d}/{MAX_DOWNLOAD_PDFS}] {fname} ({total // 1024} KB)")
        except requests.RequestException:
            continue

    print(f"Done! {downloaded} priority PDFs ready in {pdf_dir}")


if __name__ == "__main__":
    main()
