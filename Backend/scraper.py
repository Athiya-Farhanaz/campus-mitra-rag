"""
CMRTC Website & PDF Circular Scraper
1. Crawls key pages of https://cmrtc.ac.in/ (up to MAX_PAGES) and extracts clean
   text chunks into json/cmrtc_scraped.json.
2. Discovers and downloads high-value official PDF circulars (fee structure,
   transport/bus routes, academic calendar, timetables, regulations, placements)
   into Backend/pdfs/ so pdf_ingest.py can index them into the RAG knowledge base.

Uses only `requests` and Python's stdlib `html.parser`.
Run: python scraper.py
"""

from __future__ import annotations

import html as html_lib
import json
import os
import re
import time
from collections import deque
from html.parser import HTMLParser
from typing import Dict, List, Set, Tuple
from urllib.parse import urldefrag, urljoin, urlparse

import requests

ALLOWED_DOMAIN = "cmrtc.ac.in"
MAX_PAGES = 70
MAX_PDFS = 15
MAX_PDF_BYTES = 10 * 1024 * 1024  # 10 MB per PDF
REQUEST_TIMEOUT = 15
DELAY_SECONDS = 0.25

SEED_URLS = [
    "https://cmrtc.ac.in/",
    "https://cmrtc.ac.in/about-us/",
    "https://cmrtc.ac.in/vision-mission/",
    "https://cmrtc.ac.in/chairman/",
    "https://cmrtc.ac.in/director/",
    "https://cmrtc.ac.in/secretary/",
    "https://cmrtc.ac.in/dean/",
    "https://cmrtc.ac.in/admissions/",
    "https://cmrtc.ac.in/admissions-2026-27/",
    "https://cmrtc.ac.in/courses-offered/",
    "https://cmrtc.ac.in/fee-structure/",
    "https://cmrtc.ac.in/transport/",
    "https://cmrtc.ac.in/bus-routes/",
    "https://cmrtc.ac.in/hostel/",
    "https://cmrtc.ac.in/library/",
    "https://cmrtc.ac.in/facilities/",
    "https://cmrtc.ac.in/departments/",
    "https://cmrtc.ac.in/cse/",
    "https://cmrtc.ac.in/ece/",
    "https://cmrtc.ac.in/hs/",
    "https://cmrtc.ac.in/mba/",
    "https://cmrtc.ac.in/it/",
    "https://cmrtc.ac.in/csm/",
    "https://cmrtc.ac.in/csd/",
    "https://cmrtc.ac.in/academics-regulations/",
    "https://cmrtc.ac.in/academic-calendar/",
    "https://cmrtc.ac.in/syllabus/",
    "https://cmrtc.ac.in/time-table/",
    "https://cmrtc.ac.in/examinations/",
    "https://cmrtc.ac.in/placements/",
    "https://cmrtc.ac.in/training-and-placement/",
    "https://cmrtc.ac.in/student-activity-cell/",
    "https://cmrtc.ac.in/clubs/",
    "https://cmrtc.ac.in/nss/",
    "https://cmrtc.ac.in/sports/",
    "https://cmrtc.ac.in/anti-ragging/",
    "https://cmrtc.ac.in/grievance-redressal/",
    "https://cmrtc.ac.in/research/",
    "https://cmrtc.ac.in/institutions-innovation-council-iic/",
    "https://cmrtc.ac.in/iqac/",
    "https://cmrtc.ac.in/nirf/",
    "https://cmrtc.ac.in/naac/",
    "https://cmrtc.ac.in/nba/",
    "https://cmrtc.ac.in/contact/",
    "https://cmrtc.ac.in/contact-us/",
    "https://cmrtc.ac.in/scholarships/",
    "https://cmrtc.ac.in/alumni/",
]

PDF_PRIORITY_KEYWORDS = (
    "fee", "transport", "bus", "route", "hostel", "calendar",
    "timetable", "time-table", "syllabus", "regulation", "placement",
    "nirf", "naac", "admission", "cutoff", "anti-ragging", "scholarship",
    "brochure", "handbook", "circular", "notice", "exam",
)

SKIP_EXTENSIONS = (
    ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp", ".ico",
    ".zip", ".rar", ".mp4", ".mp3", ".css", ".js", ".json", ".xml",
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


class SimpleHTMLExtractor(HTMLParser):
    """Stdlib HTML parser that extracts title, clean body text, and links."""

    SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "form"}
    BLOCK_TAGS = {
        "p", "div", "section", "article", "li", "h1", "h2", "h3", "h4",
        "h5", "h6", "tr", "br", "td", "th", "blockquote",
    }

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._in_title = False
        self.title_parts: List[str] = []
        self.text_parts: List[str] = []
        self.links: List[Tuple[str, str]] = []
        self._current_href: str | None = None
        self._current_link_text: List[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if tag in self.SKIP_TAGS:
            self._skip_depth += 1
        elif tag == "title":
            self._in_title = True
        elif tag in self.BLOCK_TAGS and self._skip_depth == 0:
            self.text_parts.append("\n")

        if tag == "a":
            for k, v in attrs:
                if k == "href" and v:
                    self._current_href = v
                    self._current_link_text = []

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif tag == "title":
            self._in_title = False
        elif tag in self.BLOCK_TAGS and self._skip_depth == 0:
            self.text_parts.append("\n")

        if tag == "a" and self._current_href:
            label = re.sub(r"\s+", " ", "".join(self._current_link_text)).strip()
            self.links.append((self._current_href, label))
            self._current_href = None
            self._current_link_text = []

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)
        elif self._skip_depth == 0:
            self.text_parts.append(data)
        if self._current_href is not None:
            self._current_link_text.append(data)

    def get_title(self) -> str:
        return re.sub(r"\s+", " ", html_lib.unescape("".join(self.title_parts))).strip()

    def get_text(self) -> str:
        raw = html_lib.unescape("".join(self.text_parts))
        lines = [re.sub(r"\s+", " ", line).strip() for line in raw.splitlines()]
        cleaned: List[str] = []
        seen_short: Set[str] = set()
        for line in lines:
            if len(line) < 25:
                continue
            if line.lower() in seen_short:
                continue
            if len(line) < 80:
                seen_short.add(line.lower())
            cleaned.append(line)
        return "\n".join(cleaned)


def normalize_url(url: str) -> str:
    url, _ = urldefrag(url)
    parsed = urlparse(url)
    scheme = parsed.scheme or "https"
    netloc = parsed.netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]
    path = parsed.path or "/"
    if not path.endswith("/") and "." not in os.path.basename(path):
        path += "/"
    return f"{scheme}://{netloc}{path}"


def is_same_domain(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False
    host = parsed.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    return host == ALLOWED_DOMAIN


def is_valid_page_url(url: str) -> bool:
    if not is_same_domain(url):
        return False
    lower_path = urlparse(url).path.lower()
    if lower_path.endswith(".pdf"):
        return False
    if any(lower_path.endswith(ext) for ext in SKIP_EXTENSIONS):
        return False
    skip_keywords = (
        "wp-admin", "wp-login", "wp-json", "feed", "xmlrpc",
        "tag/", "author/", "vtour/", "gallery/",
    )
    if any(kw in lower_path for kw in skip_keywords):
        return False
    return True


def chunk_text(text: str, max_chars: int = 900, overlap: int = 120) -> List[str]:
    if not text:
        return []
    paragraphs = [p.strip() for p in text.splitlines() if p.strip()]
    chunks: List[str] = []
    current = ""
    for para in paragraphs:
        if len(para) > max_chars:
            if current:
                chunks.append(current.strip())
                current = ""
            start = 0
            while start < len(para):
                end = start + max_chars
                chunks.append(para[start:end].strip())
                if end >= len(para):
                    break
                start = max(start + 1, end - overlap)
            continue
        if len(current) + len(para) + 1 <= max_chars:
            current = f"{current}\n{para}".strip() if current else para
        else:
            if current:
                chunks.append(current.strip())
            current = para
    if current:
        chunks.append(current.strip())
    return chunks


def extract_page(html_content: str) -> Tuple[str, str, List[Tuple[str, str]]]:
    parser = SimpleHTMLExtractor()
    parser.feed(html_content)
    return parser.get_title(), parser.get_text(), parser.links


def pdf_score(url: str, label: str) -> int:
    haystack = f"{url} {label}".lower()
    return sum(1 for kw in PDF_PRIORITY_KEYWORDS if kw in haystack)


def safe_pdf_filename(url: str) -> str:
    name = os.path.basename(urlparse(url).path)
    name = re.sub(r"[^a-zA-Z0-9._-]", "_", name)
    if not name.lower().endswith(".pdf"):
        name += ".pdf"
    return name[:100]


def scrape_cmrtc(max_pages: int = MAX_PAGES) -> Tuple[List[Dict[str, str]], Dict[str, int]]:
    session = requests.Session()
    session.headers.update(HEADERS)

    queue: deque[str] = deque(normalize_url(u) for u in SEED_URLS)
    visited: Set[str] = set()
    entries: List[Dict[str, str]] = []
    seen_chunks: Set[str] = set()
    pdf_candidates: Dict[str, Tuple[int, str]] = {}

    print(f"Starting CMRTC crawl (max {max_pages} pages)...")

    while queue and len(visited) < max_pages:
        url = queue.popleft()
        if url in visited or not is_valid_page_url(url):
            continue
        visited.add(url)

        try:
            resp = session.get(url, timeout=REQUEST_TIMEOUT, allow_redirects=True)
            content_type = resp.headers.get("Content-Type", "")
            if resp.status_code != 200 or "text/html" not in content_type:
                continue

            title, body, links = extract_page(resp.text)
            if not title:
                title = urlparse(url).path.strip("/").replace("-", " ").title() or "CMRTC Home"
            title = re.sub(
                r"\s*[|\-–]\s*CMR Technical Campus.*$", "", title, flags=re.IGNORECASE
            ).strip()
            if not title:
                title = "CMR Technical Campus"

            chunks = chunk_text(body)
            added_for_page = 0
            for idx, chunk in enumerate(chunks, start=1):
                sig = re.sub(r"\s+", " ", chunk.lower())[:200]
                if sig in seen_chunks or len(chunk) < 60:
                    continue
                seen_chunks.add(sig)
                chunk_title = title if len(chunks) == 1 else f"{title} (Part {idx})"
                entries.append({
                    "title": chunk_title,
                    "text": chunk,
                    "source": url,
                    "category": "website",
                })
                added_for_page += 1

            print(f"  [{len(visited):02d}/{max_pages}] {url} -> {added_for_page} chunks")

            for href, label in links:
                abs_url = urldefrag(urljoin(url, href))[0]
                if not is_same_domain(abs_url):
                    continue
                if urlparse(abs_url).path.lower().endswith(".pdf"):
                    score = pdf_score(abs_url, label)
                    if score > 0 and (
                        abs_url not in pdf_candidates or score > pdf_candidates[abs_url][0]
                    ):
                        pdf_candidates[abs_url] = (score, label)
                else:
                    norm = normalize_url(abs_url)
                    if norm not in visited and is_valid_page_url(norm):
                        queue.append(norm)

        except requests.RequestException as exc:
            print(f"  [SKIP] {url}: {exc}")

        time.sleep(DELAY_SECONDS)

    # Sort candidates by relevance score
    ranked_pdfs = {
        url: info[0]
        for url, info in sorted(
            pdf_candidates.items(), key=lambda kv: kv[1][0], reverse=True
        )
    }
    return entries, ranked_pdfs


def download_priority_pdfs(pdf_urls: Dict[str, int], pdf_dir: str, max_pdfs: int = MAX_PDFS) -> int:
    os.makedirs(pdf_dir, exist_ok=True)
    session = requests.Session()
    session.headers.update(HEADERS)

    downloaded = 0
    for url, score in pdf_urls.items():
        if downloaded >= max_pdfs:
            break
        filename = safe_pdf_filename(url)
        dest = os.path.join(pdf_dir, filename)
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            print(f"  [PDF EXISTS] {filename}")
            downloaded += 1
            continue
        try:
            resp = session.get(url, timeout=REQUEST_TIMEOUT, stream=True)
            if resp.status_code != 200:
                continue
            ctype = resp.headers.get("Content-Type", "").lower()
            if "pdf" not in ctype and not url.lower().endswith(".pdf"):
                continue

            total = 0
            data_parts = []
            too_big = False
            for part in resp.iter_content(chunk_size=65536):
                total += len(part)
                if total > MAX_PDF_BYTES:
                    too_big = True
                    break
                data_parts.append(part)
            if too_big or total < 1024:
                continue

            with open(dest, "wb") as f:
                for part in data_parts:
                    f.write(part)
            downloaded += 1
            print(f"  [PDF {downloaded:02d}/{max_pdfs}] score={score} {filename} ({total // 1024} KB)")
        except requests.RequestException as exc:
            print(f"  [PDF SKIP] {url}: {exc}")

    return downloaded


def main() -> None:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(base_dir, "json")
    pdf_dir = os.path.join(base_dir, "pdfs")
    os.makedirs(out_dir, exist_ok=True)

    entries, ranked_pdfs = scrape_cmrtc(MAX_PAGES)
    out_path = os.path.join(out_dir, "cmrtc_scraped.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(entries)} scraped chunks to {out_path}")

    print(f"Discovered {len(ranked_pdfs)} priority PDF circulars. Downloading top {MAX_PDFS}...")
    n_pdfs = download_priority_pdfs(ranked_pdfs, pdf_dir, MAX_PDFS)
    print(f"Ready: {n_pdfs} PDFs in {pdf_dir}")


if __name__ == "__main__":
    main()
