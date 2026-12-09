import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import trafilatura
import json
from tqdm import tqdm

BASE = "https://www.kpu.ca"
OUT_FILE = "out/pages.jsonl"

def fetch(url):
    try:
        r = requests.get(url, timeout=15)
        if r.status_code == 200:
            return r.text
    except:
        return None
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

def extract_text(url):
    html = fetch(url)
    if not html:
        return None

    text = trafilatura.extract(html)

    if not text:
        return None

    if len(text) < 300:   
        return None

    return text

def main():
    print("Loading sitemap...")
    urls = parse_sitemap(urljoin(BASE, "/sitemap.xml"))
    urls = list(set(urls))

    print(f"Total URLs discovered: {len(urls)}")

    with open(OUT_FILE, "w", encoding="utf-8") as f:
        for url in tqdm(urls):
            text = extract_text(url)
            if not text:
                continue
            data = {
                "url": url,
                "text": text
            }
            f.write(json.dumps(data, ensure_ascii=False) + "\n")

    print("Done crawling.")

if __name__ == "__main__":
    main()