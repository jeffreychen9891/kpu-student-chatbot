import json
import os

IN_FILE = "out/bc_education_pages.jsonl"
OUT_FILE = "out/bc_chunks.jsonl"

CHUNK_SIZE = 800
OVERLAP = 150

def chunk_text(text, chunk_size=CHUNK_SIZE, overlap=OVERLAP):
    chunks = []
    start = 0
    text = text.strip()

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start += chunk_size - overlap

    return chunks

def main():
    os.makedirs("out", exist_ok=True)

    total_pages = 0
    total_chunks = 0

    with open(IN_FILE, "r", encoding="utf-8") as fin, \
         open(OUT_FILE, "w", encoding="utf-8") as fout:

        for line in fin:
            if not line.strip():
                continue

            data = json.loads(line)
            total_pages += 1

            url = data.get("url", "")
            title = data.get("title", "")
            text = data.get("text", "")
            source = data.get("source", "bc_gov_education")

            chunks = chunk_text(text)

            for i, chunk in enumerate(chunks):
                record = {
                    "source": source,
                    "url": url,
                    "title": title,
                    "chunk_id": i,
                    "text": chunk
                }
                fout.write(json.dumps(record, ensure_ascii=False) + "\n")
                total_chunks += 1

    print(f"Done. Pages: {total_pages}, Chunks: {total_chunks}")
    print(f"Saved to: {OUT_FILE}")

if __name__ == "__main__":
    main()