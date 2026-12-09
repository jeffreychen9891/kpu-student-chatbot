# KPU RAG 数据流水线

把 KPU 官网与 BC 省教育资料变成可检索的 FAISS 索引。脚本原本在独立仓库开发，这里按执行顺序收录，未包含抓取产物（体积大）。

## 依赖

`requests` · `beautifulsoup4` · `lxml` · `trafilatura` · `PyMuPDF` · `tiktoken` · `faiss-cpu` · `numpy` · `openai` · `tqdm`

## 执行顺序

| # | 脚本 | 输入 → 输出 | 说明 |
|---|---|---|---|
| 1 | `crawl_kpu.py` | sitemap → `out/pages.jsonl` | 递归解析 `kpu.ca/sitemap.xml`，trafilatura 抽正文，正文 < 300 字符丢弃 |
| 2 | `crawl_kpu_pdf.py` | KPU 站点 → `out/kpu_pdf_pages.jsonl`、`out/kpu_pdf_links.txt` | 找站点里的 PDF 链接，PyMuPDF 抽文本，< 200 字符丢弃 |
| 3 | `crawl_BC_ED.py` | BC 教育部站点 → `out/bc_education_pages.jsonl` | 网页抓取 |
| 4 | `crawl_bc_pdf.py` | BC 教育部 PDF → `out/bc_pdf_pages.jsonl`、`out/bc_pdf_links.txt` | 同上 |
| 5 | `clean_pages.py` | `pages.jsonl` → `kpu_web_cleaned.jsonl` | 空白与重复清理 |
| 6 | `chunk_pages.py` | 网页 → `out/chunks.jsonl` | `tiktoken cl100k_base`，800 tokens / 120 overlap，文本 < 50 丢弃 |
| 7 | `chunk_kpu_pdf.py` | KPU PDF → `out/kpu_pdf_chunks.jsonl` | 同样的切块参数，带页码 |
| 8 | `chunk_bc.py` / `chunk_bc_pdf.py` | BC 网页 / PDF → `out/bc_chunks.jsonl` 等 | 同上 |
| 9 | `filter_kpu_pdf.py` / `filter_bc_pdf.py` | 去掉页眉页脚、目录、表格残片等低质块 | 规则过滤 |
| 10 | `refilter_kpu_web.py` / `refilter_new_chunks.py` | 二次过滤：重复、过短、导航文本 | |
| 11 | `reduce_bc_pdf_chunks.py` | BC PDF 块降采样 | BC 源只作补充，控制占比 |
| 12 | `merge_all_chunks.py` | 4 个来源 → `out/all_chunks.jsonl` | 最终 73,034 块 |
| 13 | `build_index_openai.py` | `all_chunks.jsonl` → `out/index.faiss` + `out/meta.pkl` | `text-embedding-3-small`，批 32，指数退避 + 失败降批，`IndexFlatIP` + L2 归一化 |

## 关键参数

- 切块：800 tokens，overlap 120，`cl100k_base`
- 嵌入：`text-embedding-3-small`，batch 32，最多重试 8 次（`min(2^attempt, 30) + jitter`）
- 索引：`IndexFlatIP`，向量 L2 归一化（内积即余弦）
- 检索：top-20 召回，按来源加权重排后取 top-5（`kpu_web` +0.10 / `kpu_pdf` +0.08 / BC 源 +0.00～0.01）
- 生成：`gpt-4.1-mini`，temperature 0.2，只允许使用检索上下文，答案末尾附来源 URL

## 运行

```bash
cd pipeline
python crawl_kpu.py          # 需要 out/ 目录
python chunk_pages.py
python build_index_openai.py # 需要 OPENAI_API_KEY
```

输出目录 `out/` 未纳入版本库；最终把 `index.faiss`、`meta.pkl` 复制到应用仓库的 `rag_store/` 即可被 `action_kpu_rag` 使用。
