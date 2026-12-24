"""
Merges curated CMRTC knowledge (cmrtc_curated.json) with freshly scraped
website content (cmrtc_scraped.json, if present) into json/cmrtc.json.

Run: python json/build_kb.py
"""

from __future__ import annotations

import html
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
CURATED_PATH = os.path.join(HERE, "cmrtc_curated.json")
SCRAPED_PATH = os.path.join(HERE, "cmrtc_scraped.json")
DIRECTORY_PATH = os.path.join(HERE, "cmrtc_media_pdfs.json")
PDFS_PATH = os.path.join(HERE, "cmrtc_pdfs.json")
OUTPUT_PATH = os.path.join(HERE, "cmrtc.json")


def normalize_entry(entry: dict) -> dict:
    text = entry.get("text", "")
    if isinstance(text, (list, dict)):
        text = json.dumps(text, ensure_ascii=False)
    return {
        "title": html.unescape(str(entry.get("title", "CMRTC Information"))).strip(),
        "text": html.unescape(str(text)).strip(),
        "source": str(entry.get("source", "https://cmrtc.ac.in/")).strip(),
        "category": str(entry.get("category", "general")).strip(),
    }


def main() -> None:
    merged = []
    seen = set()

    for path, required in [
        (CURATED_PATH, True),
        (SCRAPED_PATH, False),
        (DIRECTORY_PATH, False),
        (PDFS_PATH, False),
    ]:
        if not os.path.exists(path):
            if required:
                raise FileNotFoundError(f"Required file missing: {path}")
            print(f"Skipping optional file (not found): {path}")
            continue

        with open(path, "r", encoding="utf-8") as f:
            raw_items = json.load(f)

        added = 0
        for item in raw_items:
            norm = normalize_entry(item)
            if not norm["text"]:
                continue
            key = (
                re.sub(r"\s+", " ", norm["title"].lower()),
                re.sub(r"\s+", " ", norm["text"].lower())[:160],
            )
            if key in seen:
                continue
            seen.add(key)
            merged.append(norm)
            added += 1
        print(f"Loaded {added} unique entries from {os.path.basename(path)}")

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=2, ensure_ascii=False)

    print(f"✅ Built {OUTPUT_PATH} with {len(merged)} total entries.")


if __name__ == "__main__":
    main()
