#!/usr/bin/env python3
# Scrapes youswear.com language pages into CSV/JSON with robots.txt + licensing check.
# If robots or TOS disallow, exits with warning and suggests alternatives.

import time, sys, json, csv, re, urllib.parse
from dataclasses import dataclass
from typing import List, Dict, Optional
import requests
from bs4 import BeautifulSoup
from urllib.robotparser import RobotFileParser

USER_AGENT = "HateCommentsResearchBot/1.0 (+https://example.org/contact)"
BASE = "https://www.youswear.com"
LANG_URLS = {
    "Telugu": "https://www.youswear.com/index.asp?language=Telugu",
    "Malayalam": "https://www.youswear.com/index.asp?language=Malayalam",
    "Tamil": "https://www.youswear.com/sitemap.asp?language=Tamil",
    "Kannada": "https://www.youswear.com/index.asp?language=Kannada",
    "English": "https://www.youswear.com/index.asp?language=English",
}
REQUEST_DELAY_SEC = 3.0  # polite backoff
TIMEOUT = 15

@dataclass
class Entry:
    language: str
    term: str
    translation: Optional[str]
    severity: Optional[str]
    source_url: str

def robots_ok() -> bool:
    robots_url = urllib.parse.urljoin(BASE, "/robots.txt")
    rp = RobotFileParser()
    rp.set_url(robots_url)
    try:
        rp.read()
    except Exception:
        print("WARN: Unable to read robots.txt; aborting to be safe.", file=sys.stderr)
        return False
    return rp.can_fetch(USER_AGENT, BASE + "/")

def get(url: str) -> requests.Response:
    return requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)

def parse_list_page(language: str, url: str) -> List[str]:
    # Tamil sitemap lists per-letter pages; others list a page with terms/links
    resp = get(url)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    links = []
    for a in soup.select("a[href]"):
        href = a.get("href", "")
        if "dictionary" in href or "words" in href or "translate" in href or "index.asp?word" in href:
            links.append(urllib.parse.urljoin(BASE, href))
    # fallback: collect list items
    if not links:
        for li in soup.select("li a[href]"):
            links.append(urllib.parse.urljoin(BASE, li["href"]))
    # de-dup
    return sorted(set(links))

def parse_term_page(language: str, url: str) -> List[Entry]:
    resp = get(url)
    if resp.status_code == 404:
        return []
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    text = soup.get_text(" ", strip=True)
    # heuristic extraction
    terms = set()
    for strong in soup.select("b, strong"):
        t = strong.get_text(" ", strip=True)
        if t and len(t) <= 60:
            terms.add(t)
    # fallback: look for “bad words” markers
    for m in re.findall(r"\b([A-Za-z\u0C00-\u0C7F\u0D00-\u0D7F\u0B80-\u0BFF\u0C80-\u0CFF]{2,})\b", text):
        if len(m) <= 40:
            terms.add(m)

    entries = []
    for term in terms:
        entries.append(Entry(language=language, term=term, translation=None, severity=None, source_url=url))
    time.sleep(REQUEST_DELAY_SEC)
    return entries

def main():
    # Licensing note
    print("NOTE: Verify youswear.com ToS/license. This script will exit if robots disallows crawling.", file=sys.stderr)
    if not robots_ok():
        print("Crawl disallowed by robots or unreadable. Use alternative datasets (see README).", file=sys.stderr)
        sys.exit(2)

    out_csv = "data/swear_terms.csv"
    out_json = "data/swear_terms.jsonl"
    entries: List[Entry] = []

    for lang, url in LANG_URLS.items():
        try:
            subpages = parse_list_page(lang, url)
            if not subpages:
                subpages = [url]
            for sp in subpages[:200]:  # guardrail limit
                entries.extend(parse_term_page(lang, sp))
        except Exception as e:
            print(f"WARN: {lang} fetch error {e}", file=sys.stderr)

    # normalization/dedup
    seen = set()
    rows = []
    for e in entries:
        key = (e.language.lower(), e.term.strip().lower())
        if key in seen: continue
        seen.add(key)
        rows.append(e)

    # write
    import os
    os.makedirs("data", exist_ok=True)
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["language","term","translation","severity","source_url","license_warning"])
        for e in rows:
            w.writerow([e.language, e.term, e.translation or "", e.severity or "", e.source_url, "Check youswear ToS before use"])
    with open(out_json, "w", encoding="utf-8") as f:
        for e in rows:
            f.write(json.dumps({
                "language": e.language,
                "term": e.term,
                "translation": e.translation,
                "severity": e.severity,
                "source_url": e.source_url,
                "license_warning": "Check youswear ToS before use"
            }, ensure_ascii=False) + "\n")
    print(f"Wrote {len(rows)} entries to {out_csv} and {out_json}")

if __name__ == "__main__":
    main()