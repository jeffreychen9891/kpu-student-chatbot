import json
import re
import hashlib

IN_FILE = "out/chunks.jsonl"   # 你原来的 KPU网页
OUT_FILE = "out/kpu_web_cleaned.jsonl"

MIN_LEN = 200

# ❌ 垃圾内容关键词
DROP_KEYWORDS = [
    "click here",
    "learn more",
    "read more",
    "contact us",
    "copyright",
    "all rights reserved",
    "privacy policy",
    "terms of use",
    "back to top",
    "menu",
    "navigation",
    "login",
    "sign in",
    "search",
    "home page"
]

# ✅ 保留关键词（KPU核心内容）
KEEP_KEYWORDS = [
    "student",
    "program",
    "admission",
    "tuition",
    "course",
    "academic",
    "degree",
    "diploma",
    "financial aid",
    "international student",
    "co-op",
    "career",
    "support",
    "service"
]

def normalize(text):
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def hash_text(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()

def should_keep(text, url, title):
    full = normalize(f"{title} {url} {text}")

    # 太短
    if len(text.strip()) < MIN_LEN:
        return False

    # 垃圾内容
    if any(k in full for k in DROP_KEYWORDS):
        return False

    # 必须包含有用信息
    if any(k in full for k in KEEP_KEYWORDS):
        return True

    return False


def main():
    seen = set()

    kept = 0
    dropped_short = 0
    dropped_dup = 0
    dropped_rule = 0

    with open(IN_FILE, encoding="utf-8") as fin, \
         open(OUT_FILE, "w", encoding="utf-8") as fout:

        for line in fin:
            if not line.strip():
                continue

            data = json.loads(line)

            text = data.get("text", "")
            url = data.get("url", "")
            title = data.get("title", "")

            # 去短
            if len(text.strip()) < MIN_LEN:
                dropped_short += 1
                continue

            norm = normalize(text)
            h = hash_text(norm)

            # 去重
            if h in seen:
                dropped_dup += 1
                continue

            if not should_keep(text, url, title):
                dropped_rule += 1
                continue

            seen.add(h)
            fout.write(json.dumps(data, ensure_ascii=False) + "\n")
            kept += 1

    print("\nKPU Web Clean Result:")
    print(f"Kept: {kept}")
    print(f"Dropped short: {dropped_short}")
    print(f"Dropped duplicate: {dropped_dup}")
    print(f"Dropped by rule: {dropped_rule}")
    print(f"Saved to: {OUT_FILE}")


if __name__ == "__main__":
    main()