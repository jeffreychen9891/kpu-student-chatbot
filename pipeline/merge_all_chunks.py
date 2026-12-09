import os

FILES = [
    "out/kpu_web_cleaned.jsonl",      
    "out/bc_chunks_refiltered.jsonl",
    "out/bc_pdf_chunks_reduced.jsonl",
    "out/kpu_pdf_chunks_refiltered.jsonl"
]

OUT_FILE = "out/all_chunks.jsonl"


def main():
    # 如果已存在就删掉
    if os.path.exists(OUT_FILE):
        os.remove(OUT_FILE)

    total_lines = 0

    with open(OUT_FILE, "w", encoding="utf-8") as fout:
        for file in FILES:
            if not os.path.exists(file):
                print(f"[WARN] Missing file: {file}")
                continue

            print(f"Merging: {file}")

            with open(file, "r", encoding="utf-8") as fin:
                for line in fin:
                    if line.strip():
                        fout.write(line)
                        total_lines += 1

    print("\nDone merging.")
    print(f"Total chunks: {total_lines}")
    print(f"Saved to: {OUT_FILE}")


if __name__ == "__main__":
    main()