import os
import json
import re
import hashlib

# 输入文件
BC_WEB_IN = "out/bc_chunks.jsonl"
BC_PDF_IN = "out/bc_pdf_chunks.jsonl"
KPU_PDF_IN = "out/kpu_pdf_chunks.jsonl"

# 输出文件
BC_WEB_OUT = "out/bc_chunks_refiltered.jsonl"
BC_PDF_OUT = "out/bc_pdf_chunks_refiltered.jsonl"
KPU_PDF_OUT = "out/kpu_pdf_chunks_refiltered.jsonl"
MERGED_OUT = "out/new_chunks_refiltered.jsonl"

MIN_LEN = 180

# --------- 关键词规则 ---------

# BC 网页：偏官方教育内容
BC_WEB_KEEP = [
    "education", "student", "learning", "funding", "curriculum",
    "policy", "framework", "school", "post-secondary", "adult education",
    "financial aid", "grant", "bursary", "support"
]
BC_WEB_DROP = [
    "newsletter", "brochure", "feedback", "survey", "template",
    "appendix", "draft", "copyright", "all rights reserved"
]

# KPU PDF：偏高价值校内文档
KPU_PDF_KEEP = [
    "policy", "handbook", "guide", "calendar", "academic",
    "student", "program", "regulation", "admission", "registrar",
    "appeal", "tuition", "financial", "support"
]
KPU_PDF_DROP = [
    "syllabus", "outline", "timetable", "schedule", "form",
    "invoice", "receipt", "application form", "worksheet",
    "newsletter", "brochure"
]

# BC PDF：你说先这样，所以这里只做基础清洗，不强筛
BC_PDF_DROP = [
    "newsletter", "brochure"
]

# --------- 工具函数 ---------

def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"\s+", " ", text).strip()
    return text

def text_hash(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()

def is_too_short(text: str) -> bool:
    return len(text.strip()) < MIN_LEN

def contains_any(full: str, keywords: list[str]) -> bool:
    return any(k in full for k in keywords)

def should_keep_bc_web(text: str, url: str, title: str) -> bool:
    full = normalize_text(f"{title} {url} {text}")
    if contains_any(full, BC_WEB_DROP):
        return False
    return contains_any(full, BC_WEB_KEEP)

def should_keep_kpu_pdf(text: str, url: str, title: str) -> bool:
    full = normalize_text(f"{title} {url} {text}")
    if contains_any(full, KPU_PDF_DROP):
        return False
    return contains_any(full, KPU_PDF_KEEP)

def should_keep_bc_pdf(text: str, url: str, title: str) -> bool:
    full = normalize_text(f"{title} {url} {text}")
    if contains_any(full, BC_PDF_DROP):
        return False
    return True

def process_file(infile: str, outfile: str, mode: str):
    seen = set()
    kept = 0
    dropped_short = 0
    dropped_dup = 0
    dropped_rule = 0

    with open(infile, "r", encoding="utf-8") as fin, \
         open(outfile, "w", encoding="utf-8") as fout:

        for line in fin:
            if not line.strip():
                continue

            data = json.loads(line)
            text = data.get("text", "")
            url = data.get("url", "")
            title = data.get("title", "")

            if is_too_short(text):
                dropped_short += 1
                continue

            norm = normalize_text(text)
            h = text_hash(norm)

            if h in seen:
                dropped_dup += 1
                continue

            if mode == "bc_web":
                keep = should_keep_bc_web(text, url, title)
            elif mode == "bc_pdf":
                keep = should_keep_bc_pdf(text, url, title)
            elif mode == "kpu_pdf":
                keep = should_keep_kpu_pdf(text, url, title)
            else:
                keep = True

            if not keep:
                dropped_rule += 1
                continue

            seen.add(h)
            fout.write(json.dumps(data, ensure_ascii=False) + "\n")
            kept += 1

    print(f"\n[{mode}]")
    print(f"Kept: {kept}")
    print(f"Dropped short: {dropped_short}")
    print(f"Dropped duplicate: {dropped_dup}")
    print(f"Dropped by rule: {dropped_rule}")
    print(f"Saved to: {outfile}")

def merge_files(files: list[str], outfile: str):
    total = 0
    with open(outfile, "w", encoding="utf-8") as fout:
        for f in files:
            if not os.path.exists(f):
                print(f"[WARN] Missing file: {f}")
                continue
            with open(f, "r", encoding="utf-8") as fin:
                for line in fin:
                    if line.strip():
                        fout.write(line)
                        total += 1
    print(f"\nMerged total chunks: {total}")
    print(f"Saved to: {outfile}")

def main():
    process_file(BC_WEB_IN, BC_WEB_OUT, "bc_web")
    process_file(BC_PDF_IN, BC_PDF_OUT, "bc_pdf")
    process_file(KPU_PDF_IN, KPU_PDF_OUT, "kpu_pdf")

    merge_files(
        [BC_WEB_OUT, BC_PDF_OUT, KPU_PDF_OUT],
        MERGED_OUT
    )

if __name__ == "__main__":
    main()