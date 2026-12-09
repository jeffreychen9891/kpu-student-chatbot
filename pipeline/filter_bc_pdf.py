import json

IN_FILE = "out/bc_pdf_chunks.jsonl"
OUT_FILE = "out/bc_pdf_filtered_chunks.jsonl"

# ✅ 高价值关键词
KEEP_KEYWORDS = [
    "policy",
    "report",
    "guideline",
    "framework",
    "curriculum",
    "funding",
    "education",
    "student",
    "learning"
]

# ❌ 垃圾/低价值
DROP_KEYWORDS = [
    "consultation",
    "draft",
    "appendix",
    "form",
    "template",
    "application",
    "brochure",
    "newsletter"
]

def should_keep(text, url, title):
    full = (text + " " + url + " " + title).lower()

    if any(x in full for x in DROP_KEYWORDS):
        return False

    if any(x in full for x in KEEP_KEYWORDS):
        return True

    return False


def main():
    kept = 0
    dropped = 0

    with open(IN_FILE, encoding="utf-8") as fin, \
         open(OUT_FILE, "w", encoding="utf-8") as fout:

        for line in fin:
            data = json.loads(line)

            text = data.get("text", "")
            url = data.get("url", "")
            title = data.get("title", "")

            if should_keep(text, url, title):
                fout.write(json.dumps(data, ensure_ascii=False) + "\n")
                kept += 1
            else:
                dropped += 1

    print(f"Kept BC chunks: {kept}")
    print(f"Dropped BC chunks: {dropped}")
    print(f"Saved to: {OUT_FILE}")


if __name__ == "__main__":
    main()