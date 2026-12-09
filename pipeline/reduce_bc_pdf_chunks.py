import json
from collections import defaultdict

IN_FILE = "out/bc_pdf_chunks_refiltered.jsonl"
OUT_FILE = "out/bc_pdf_chunks_reduced.jsonl"

# 每个PDF最多保留多少个chunk
MAX_CHUNKS_PER_DOC = 25

# 低价值关键词
DROP_KEYWORDS = [
    "appendix",
    "newsletter",
    "brochure",
    "feedback",
    "survey",
    "template",
    "draft"
]

def should_drop(data):
    text = data.get("text", "").lower()
    title = data.get("title", "").lower()
    url = data.get("url", "").lower()
    full = f"{title} {url} {text}"

    return any(k in full for k in DROP_KEYWORDS)

def main():
    kept = 0
    dropped_rule = 0
    dropped_over_limit = 0

    per_doc_count = defaultdict(int)

    with open(IN_FILE, "r", encoding="utf-8") as fin, \
         open(OUT_FILE, "w", encoding="utf-8") as fout:

        for line in fin:
            if not line.strip():
                continue

            data = json.loads(line)
            url = data.get("url", "")

            if should_drop(data):
                dropped_rule += 1
                continue

            if per_doc_count[url] >= MAX_CHUNKS_PER_DOC:
                dropped_over_limit += 1
                continue

            fout.write(json.dumps(data, ensure_ascii=False) + "\n")
            per_doc_count[url] += 1
            kept += 1

    print(f"Kept BC PDF chunks: {kept}")
    print(f"Dropped by keyword rule: {dropped_rule}")
    print(f"Dropped by per-doc limit: {dropped_over_limit}")
    print(f"Unique BC PDF docs: {len(per_doc_count)}")
    print(f"Saved to: {OUT_FILE}")

if __name__ == "__main__":
    main()