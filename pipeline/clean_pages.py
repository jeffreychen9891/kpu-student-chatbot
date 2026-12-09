import json

IN_FILE = "out/pages.jsonl"
OUT_FILE = "out/pages_clean.jsonl"

seen_sha = set()
kept = 0
total = 0

with open(IN_FILE, "r", encoding="utf-8") as f_in, open(OUT_FILE, "w", encoding="utf-8") as f_out:
    for line in f_in:
        total += 1
        obj = json.loads(line)

        sha = obj.get("text_sha1")
        if sha in seen_sha:
            continue
        seen_sha.add(sha)

        f_out.write(json.dumps(obj, ensure_ascii=False) + "\n")
        kept += 1

print(f"Total: {total}, Kept: {kept}, Removed duplicates: {total-kept}")