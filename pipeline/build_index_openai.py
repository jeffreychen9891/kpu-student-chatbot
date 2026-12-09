import os, json, time, pickle
from pathlib import Path
import numpy as np
import faiss
from tqdm import tqdm
from openai import OpenAI

client = OpenAI()

IN_FILE = Path("out/chunksBC.jsonl")
INDEX_FILE = Path("out/index.faiss")
META_FILE = Path("out/meta.pkl")

EMB_MODEL = "text-embedding-3-small"
BATCH = 32

def iter_chunks():
    with IN_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)

import random
import traceback

def embed_batch(texts, max_retries=8):
    """
    更稳：
    - 打印真实异常（不再吞掉）
    - 指数退避 + 抖动（对 429 / 5xx 特别有效）
    - 如果一直失败：自动把 batch 砍半，直到单条（用来躲“某条文本过长/坏数据”）
    """
    batch = list(texts)

    while True:
        last_err = None

        for attempt in range(1, max_retries + 1):
            try:
                res = client.embeddings.create(model=EMB_MODEL, input=batch)
                return [d.embedding for d in res.data]

            except Exception as e:
                last_err = e
                print(f"\n[embed_batch] size={len(batch)} attempt {attempt}/{max_retries} failed: {repr(e)}")
                # 想看完整堆栈就打开这行
                traceback.print_exc()

                # 指数退避 + 抖动
                sleep_s = min(2 ** attempt, 30) + random.random()
                time.sleep(sleep_s)

        if len(batch) == 1:
            t = batch[0]
            print("\n[embed_batch] Single item still failing.")
            print("Text length:", len(t))
            print("Text preview:", t[:300].replace("\n", " "))
            raise RuntimeError(f"Embedding failed for a single text. Last error: {repr(last_err)}") from last_err

        mid = max(1, len(batch) // 2)
        print(f"\n[embed_batch] Reducing batch size from {len(batch)} -> {mid} and retrying...")
        batch = batch[:mid]

def main():
    os.makedirs("out", exist_ok=True)

    metas = []
    vecs = []

    batch_texts, batch_meta = [], []

    for obj in tqdm(iter_chunks(), desc="Embedding"):
        batch_texts.append(obj["text"])
        batch_meta.append({"id": obj["id"], "url": obj["url"], "chunk_id": obj["chunk_id"], "text": obj["text"]})

        if len(batch_texts) >= BATCH:
            embs = embed_batch(batch_texts)
            vecs.extend(embs)
            metas.extend(batch_meta)
            batch_texts, batch_meta = [], []

    if batch_texts:
        embs = embed_batch(batch_texts)
        vecs.extend(embs)
        metas.extend(batch_meta)

    X = np.array(vecs, dtype="float32")
    faiss.normalize_L2(X)

    dim = X.shape[1]
    index = faiss.IndexFlatIP(dim) 
    index.add(X)

    faiss.write_index(index, str(INDEX_FILE))
    with META_FILE.open("wb") as f:
        pickle.dump(metas, f)

    print("Saved index:", INDEX_FILE)
    print("Saved meta:", META_FILE)
    print("Vectors:", X.shape)

if __name__ == "__main__":
    main()