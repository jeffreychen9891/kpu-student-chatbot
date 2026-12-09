import json, re
from pathlib import Path
from tqdm import tqdm

import tiktoken

IN_FILE = Path("out/pages.jsonl")
OUT_FILE = Path("out/chunks.jsonl")

ENC = tiktoken.get_encoding("cl100k_base")  
MAX_TOKENS = 800
OVERLAP_TOKENS = 120

def clean_text(s: str) -> str:
    s = re.sub(r"\s+\n", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s.strip()

def chunk_by_tokens(text: str):
    tokens = ENC.encode(text)
    chunks = []
    start = 0
    while start < len(tokens):
        end = min(start + MAX_TOKENS, len(tokens))
        chunk_tokens = tokens[start:end]
        chunks.append(ENC.decode(chunk_tokens))
        if end == len(tokens):
            break
        start = max(0, end - OVERLAP_TOKENS)
    return chunks

def main():
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    n_in = 0
    n_out = 0

    with IN_FILE.open("r", encoding="utf-8") as f_in, OUT_FILE.open("w", encoding="utf-8") as f_out:
        for line in tqdm(f_in, desc="Chunking"):
            if not line.strip():
                continue
            n_in += 1
            obj = json.loads(line)
            url = obj.get("url", "")
            text = clean_text(obj.get("text", ""))

            if len(text) < 50:
                continue

            chunks = chunk_by_tokens(text)
            for i, ch in enumerate(chunks):
                rec = {
                    "id": f"{n_in}-{i}",
                    "url": url,
                    "chunk_id": i,
                    "text": ch
                }
                f_out.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n_out += 1

    print(f"Pages in: {n_in}")
    print(f"Chunks out: {n_out}")
    print(f"Saved to: {OUT_FILE}")

if __name__ == "__main__":
    main()