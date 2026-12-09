import os
import json
import time
import requests
import trafilatura

from bs4 import BeautifulSoup
from tqdm import tqdm
from urllib.parse import urlparse

# =========================
# Config
# =========================
SITEMAPS = [
    "https://www2.gov.bc.ca/sitemap/sitemap_pages_1.xml",
    "https://www2.gov.bc.ca/sitemap/sitemap_pages_2.xml",
]

ALLOWED_PREFIXES = [
    "https://www2.gov.bc.ca/gov/content/education-training",
]

OUT_FILE = "out/bc_education_pages.jsonl"
MIN_TEXT_LEN = 300
REQUEST_DELAY = 0.4   # polite crawling

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
}

# skip non-html style resources
SKIP_EXTENSIONS = (
    ".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg",
    ".doc", ".docx", ".xls", ".xlsx", ".zip", ".mp4", ".mp3"
)

# optional bad patterns
SKIP_URL_CONTAINS = [
    "/news",
    "/forms",
]

# =========================
# Helpers
# =========================
def ensure_output_dir():
    os.makedirs(os.path.dirname(OUT_FILE), exist_ok=True)

def fetch(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=20)
        if r.status_code == 200:
            return r.text
        else:
            print(f"[WARN] {r.status_code} -> {url}")
            return None
    except Exception as e:
        print(f"[ERROR] fetch failed: {url} -> {e}")
        return None

def is_allowed_url(url):
    if not url.startswith("https://www2.gov.bc.ca/"):
        return False

    if not any(url.startswith(prefix) for prefix in ALLOWED_PREFIXES):
        return False

    lower = url.lower()

    if any(lower.endswith(ext) for ext in SKIP_EXTENSIONS):
        return False

    if any(part in lower for part in SKIP_URL_CONTAINS):
        return False

    return True

def parse_sitemap(sitemap_url):
    xml = fetch(sitemap_url)
    if not xml:
        return []

    soup = BeautifulSoup(xml, "xml")

    # if this sitemap points to other sitemaps
    if soup.find("sitemapindex"):
        urls = []
        for loc in soup.find_all("loc"):
            sub = loc.text.strip()
            urls.extend(parse_sitemap(sub))
        return urls

    # normal urlset sitemap
    urls = []
    for loc in soup.find_all("loc"):
        url = loc.text.strip()
        if is_allowed_url(url):
            urls.append(url)

    return urls

def clean_title(soup):
    if soup.title and soup.title.text:
        return soup.title.text.strip()
    return ""

def extract_text_and_meta(url):
    html = fetch(url)
    if not html:
        return None

    soup = BeautifulSoup(html, "html.parser")
    title = clean_title(soup)

    text = trafilatura.extract(
        html,
        include_comments=False,
        include_tables=True,
        no_fallback=False
    )

    if not text:
        return None

    text = text.strip()
    if len(text) < MIN_TEXT_LEN:
        return None

    return {
        "source": "bc_gov_education",
        "url": url,
        "title": title,
        "text": text
    }

def dedupe_keep_order(items):
    return list(dict.fromkeys(items))

# =========================
# Main
# =========================
def main():
    ensure_output_dir()

    print("Loading sitemaps...")
    urls = []
    for sitemap in SITEMAPS:
        found = parse_sitemap(sitemap)
        print(f"Found {len(found)} urls from {sitemap}")
        urls.extend(found)

    urls = dedupe_keep_order(urls)
    print(f"Total filtered URLs: {len(urls)}")

    saved = 0
    skipped = 0

    with open(OUT_FILE, "w", encoding="utf-8") as f:
        for url in tqdm(urls):
            data = extract_text_and_meta(url)
            if not data:
                skipped += 1
                time.sleep(REQUEST_DELAY)
                continue

            f.write(json.dumps(data, ensure_ascii=False) + "\n")
            saved += 1
            time.sleep(REQUEST_DELAY)

    print("\nDone.")
    print(f"Saved pages: {saved}")
    print(f"Skipped pages: {skipped}")
    print(f"Output file: {OUT_FILE}")

if __name__ == "__main__":
    main()