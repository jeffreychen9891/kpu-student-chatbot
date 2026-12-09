import os

FILES = [
    "out/bc_chunks.jsonl",           # BC网页
    "out/bc_pdf_chunks.jsonl",       # BC PDF
    "out/kpu_pdf_chunks.jsonl"       # KPU PDF
]

OUT_FILE = "out/new_chunks.jsonl"


def main():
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
    print(f"Total new chunks: {total_lines}")
    print(f"Saved to: {OUT_FILE}")


if __name__ == "__main__":
    main()