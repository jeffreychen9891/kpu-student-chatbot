import os
import json
import time
import requests
import fitz
import urllib3

from bs4 import BeautifulSoup
from tqdm import tqdm
from urllib.parse import urljoin

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE = "https://www.kpu.ca"
SITEMAP_URL = urljoin(BASE, "/sitemap.xml")

OUT_FILE = "out/kpu_pdf_pages.jsonl"
PDF_LINKS_FILE = "out/kpu_pdf_links.txt"

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}

REQUEST_DELAY = 0.2
MIN_TEXT_LEN = 200

MAX_PAGES = None   # 测试可改成 200
MAX_PDFS = None    # 测试可改成 50


def fetch(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=30, verify=False)
        if r.status_code == 200:
            return r.text
        print(f"[WARN] {r.status_code}: {url}")
    except Exception as e:
        print(f"[ERROR] fetch failed: {url} -> {e}")
    return None


def parse_sitemap(url):
    xml = fetch(url)
    if not xml:
        return []

    soup = BeautifulSoup(xml, "xml")

    if soup.find("sitemapindex"):
        urls = []
        for loc in soup.find_all("loc"):
            sub_url = loc.text.strip()
            urls.extend(parse_sitemap(sub_url))
        return urls

    return [loc.text.strip() for loc in soup.find_all("loc")]


def collect_kpu_pages():
    print("Loading KPU sitemap...")
    urls = parse_sitemap(SITEMAP_URL)
    urls = list(dict.fromkeys(urls))

    page_urls = []
    for url in urls:
        lower = url.lower()

        if not url.startswith("https://www.kpu.ca"):
            continue

        if lower.endswith((
            ".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg",
            ".doc", ".docx", ".xls", ".xlsx", ".zip"
        )):
            continue

        page_urls.append(url)

    return page_urls


def collect_pdf_links_from_pages(page_urls):
    pdf_links = set()

    if MAX_PAGES is not None:
        page_urls = page_urls[:MAX_PAGES]

    print(f"Scanning {len(page_urls)} KPU pages for PDF links...")

    for url in tqdm(page_urls):
        html = fetch(url)
        if not html:
            time.sleep(REQUEST_DELAY)
            continue

        try:
            soup = BeautifulSoup(html, "html.parser")
            for a in soup.find_all("a", href=True):
                href = a["href"].strip()
                full_url = urljoin(url, href).split("#")[0].strip()

                if full_url.lower().endswith(".pdf") and full_url.startswith("https://www.kpu.ca"):
                    pdf_links.add(full_url)
        except Exception as e:
            print(f"[WARN] parse failed: {url} -> {e}")

        time.sleep(REQUEST_DELAY)

    pdf_links = sorted(pdf_links)

    if MAX_PDFS is not None:
        pdf_links = pdf_links[:MAX_PDFS]

    return pdf_links


def download_pdf(pdf_url):
    try:
        r = requests.get(
            pdf_url,
            headers=HEADERS,
            timeout=40,
            verify=False,
            allow_redirects=True
        )
        if r.status_code != 200:
            print(f"[WARN] PDF download failed {r.status_code}: {pdf_url}")
            return None

        content_type = r.headers.get("Content-Type", "").lower()
        if "pdf" not in content_type and not pdf_url.lower().endswith(".pdf"):
            print(f"[WARN] Not a PDF response: {pdf_url}")
            return None

        return r.content

    except Exception as e:
        print(f"[ERROR] PDF download failed: {pdf_url} -> {e}")
        return None


def extract_pdf(pdf_url):
    pdf_bytes = download_pdf(pdf_url)
    if not pdf_bytes:
        return None

    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")

        title = ""
        meta = doc.metadata
        if meta and meta.get("title"):
            title = meta.get("title", "").strip()

        text_parts = []
        for page in doc:
            try:
                text = page.get_text().strip()
                if text:
                    text_parts.append(text)
            except Exception as e:
                print(f"[WARN] Page parse failed in {pdf_url}: {e}")

        text = "\n".join(text_parts).strip()

        if len(text) < MIN_TEXT_LEN:
            return None

        return {
            "source": "kpu_pdf",
            "url": pdf_url,
            "title": title,
            "text": text
        }

    except Exception as e:
        print(f"[ERROR] PDF parse failed: {pdf_url} -> {e}")
        return None


def main():
    os.makedirs("out", exist_ok=True)

    page_urls = collect_kpu_pages()
    print(f"Total KPU pages from sitemap: {len(page_urls)}")

    pdf_links = collect_pdf_links_from_pages(page_urls)
    print(f"Total KPU PDF links found: {len(pdf_links)}")

    with open(PDF_LINKS_FILE, "w", encoding="utf-8") as f:
        for link in pdf_links:
            f.write(link + "\n")

    saved = 0
    skipped = 0

    print("Downloading and extracting KPU PDFs...")
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        for pdf_url in tqdm(pdf_links):
            data = extract_pdf(pdf_url)
            if not data:
                skipped += 1
                continue

            f.write(json.dumps(data, ensure_ascii=False) + "\n")
            saved += 1

    print("\nDone.")
    print(f"Saved PDFs: {saved}")
    print(f"Skipped PDFs: {skipped}")
    print(f"Saved to: {OUT_FILE}")
    print(f"PDF links list: {PDF_LINKS_FILE}")


if __name__ == "__main__":
    main()