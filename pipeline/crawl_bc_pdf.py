import os
import json
import time
import requests
import fitz  # PyMuPDF
import urllib3

from bs4 import BeautifulSoup
from tqdm import tqdm
from urllib.parse import urljoin

# 关闭 verify=False 的警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE = "https://www2.gov.bc.ca"

START_PAGES = [
    "https://www2.gov.bc.ca/gov/content/education-training",
    "https://www2.gov.bc.ca/gov/content/education-training/k-12",
    "https://www2.gov.bc.ca/gov/content/education-training/post-secondary-education",
    "https://www2.gov.bc.ca/gov/content/education-training/adult-education",
    "https://www2.gov.bc.ca/gov/content/education-training/early-learning",
]

OUT_FILE = "out/bc_pdf_pages.jsonl"
PDF_LINKS_FILE = "out/bc_pdf_links.txt"

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}

REQUEST_DELAY = 0.3
MIN_TEXT_LEN = 200
MAX_PDFS = None   # 先测试可改成 100；全部跑就保持 None

visited_pages = set()
pdf_links = set()


def fetch_html(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=20, verify=False)
        if r.status_code == 200:
            return r.text
        print(f"[WARN] HTML {r.status_code}: {url}")
        return None
    except Exception as e:
        print(f"[ERROR] HTML fetch failed: {url} -> {e}")
        return None


def is_valid_page(url):
    if not url.startswith("https://www2.gov.bc.ca/"):
        return False
    if "/gov/content/education-training" not in url:
        return False
    return True


def normalize_url(url):
    # 去掉锚点
    return url.split("#")[0].strip()


def crawl_page_for_pdfs(url):
    url = normalize_url(url)

    if url in visited_pages:
        return
    visited_pages.add(url)

    html = fetch_html(url)
    if not html:
        return

    soup = BeautifulSoup(html, "html.parser")

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        full_url = normalize_url(urljoin(url, href))

        if full_url.lower().endswith(".pdf"):
            pdf_links.add(full_url)
        elif is_valid_page(full_url):
            crawl_page_for_pdfs(full_url)

    time.sleep(REQUEST_DELAY)


def download_pdf_bytes(pdf_url):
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


def extract_pdf_text(pdf_url):
    pdf_bytes = download_pdf_bytes(pdf_url)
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
                page_text = page.get_text().strip()
                if page_text:
                    text_parts.append(page_text)
            except Exception as e:
                print(f"[WARN] Page parse failed in {pdf_url}: {e}")

        text = "\n".join(text_parts).strip()

        if len(text) < MIN_TEXT_LEN:
            return None

        return {
            "source": "bc_gov_education_pdf",
            "url": pdf_url,
            "title": title,
            "text": text
        }

    except Exception as e:
        print(f"[ERROR] PDF parse failed: {pdf_url} -> {e}")
        return None


def save_pdf_links():
    with open(PDF_LINKS_FILE, "w", encoding="utf-8") as f:
        for link in sorted(pdf_links):
            f.write(link + "\n")


def main():
    os.makedirs("out", exist_ok=True)

    print("Step 1: Crawling BC education pages for PDF links...")
    for page in START_PAGES:
        crawl_page_for_pdfs(page)

    print(f"Total PDF links found: {len(pdf_links)}")
    save_pdf_links()

    links_to_process = sorted(pdf_links)
    if MAX_PDFS is not None:
        links_to_process = links_to_process[:MAX_PDFS]

    print("Step 2: Downloading and extracting PDF text...")
    saved = 0
    skipped = 0

    with open(OUT_FILE, "w", encoding="utf-8") as f:
        for pdf_url in tqdm(links_to_process):
            data = extract_pdf_text(pdf_url)
            if not data:
                skipped += 1
                time.sleep(REQUEST_DELAY)
                continue

            f.write(json.dumps(data, ensure_ascii=False) + "\n")
            saved += 1
            time.sleep(REQUEST_DELAY)

    print("\nDone.")
    print(f"Saved PDFs: {saved}")
    print(f"Skipped PDFs: {skipped}")
    print(f"PDF text file: {OUT_FILE}")
    print(f"PDF link list: {PDF_LINKS_FILE}")


if __name__ == "__main__":
    main()