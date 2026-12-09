import json

IN_FILE = "out/kpu_pdf_pages.jsonl"
OUT_FILE = "out/kpu_pdf_filtered.jsonl"

# ✅ 保留关键词
KEEP_KEYWORDS = [
    "policy",
    "handbook",
    "guide",
    "calendar",
    "student",
    "academic",
    "program",
    "regulation"
]

# ❌ 删除关键词
DROP_KEYWORDS = [
    "syllabus",
    "outline",
    "schedule",
    "timetable",
    "form",
    "invoice",
    "receipt",
    "application",
    "brochure"
]

def should_keep(url, title):
    text = (url + " " + title).lower()

    if any(x in text for x in DROP_KEYWORDS):
        return False

    if any(x in text for x in KEEP_KEYWORDS):
        return True

    return False


def main():
    kept = 0
    dropped = 0

    with open(IN_FILE, encoding="utf-8") as fin, \
         open(OUT_FILE, "w", encoding="utf-8") as fout:

        for line in fin:
            data = json.loads(line)

            url = data.get("url", "")
            title = data.get("title", "")

            if should_keep(url, title):
                fout.write(json.dumps(data, ensure_ascii=False) + "\n")
                kept += 1
            else:
                dropped += 1

    print(f"Kept PDFs: {kept}")
    print(f"Dropped PDFs: {dropped}")
    print(f"Saved to: {OUT_FILE}")


if __name__ == "__main__":
    main()