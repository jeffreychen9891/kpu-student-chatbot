# KPU Student Support Chatbot

A student-support chatbot for Kwantlen Polytechnic University (KPU): **Rasa 3.6 + RAG (FAISS + OpenAI) + Flask + React + MySQL**, orchestrated with `docker-compose`.

> Team course project. This repository is a copy of the team repo, plus the data-pipeline scripts I wrote (`pipeline/`) and this README.
> Original team repository: <https://github.com/Asmaalmasrii/Final-Project-Student-Chatbot>

## 我负责的部分（jeffreychen9891，14 / 23 commits）

| 模块 | 内容 |
|---|---|
| 数据采集 | 从 KPU 官网 sitemap 递归抓取 **13,447 个网页**；抓取 **4,287 页** KPU PDF 与 **3,840 页** BC 省教育 PDF |
| 知识库构建 | 清洗、按 token 切块（**800 tokens / 120 overlap**）、来源过滤与重排，合并为 **73,034 个块** |
| 向量检索 | OpenAI `text-embedding-3-small` 批量嵌入（指数退避、失败自动降批），FAISS `IndexFlatIP` + L2 归一化，索引 **449 MB** |
| RAG 服务 | Rasa custom action `action_kpu_rag`：top-20 召回 → 来源优先重排 → top-5 → `gpt-4.1-mini` 只依据上下文作答，并附引用来源 |
| 后端集成 | Flask 会话 / 聊天历史 / 管理员 FAQ、MySQL schema、Rasa webhook 转发、docker-compose 五服务编排 |
| 工程化 | 提交前排除 449 MB 索引与密钥；补齐 .gitignore；整理可复现的运行说明 |

队友：**Prabhnoor Hans**（UI 设计）、**Stefbonsu**（页面代码）、**Asmaalmasrii**（初始上传 / 仓库 owner）。

我的提交记录：<https://github.com/Asmaalmasrii/Final-Project-Student-Chatbot/commits?author=jeffreychen9891>

## 架构

```
浏览器 → Flask /chat → Rasa REST webhook → NLU (ask_kpu / nlu_fallback)
       → action_kpu_rag（OpenAI embedding → FAISS top-20 → 来源重排 top-5 → gpt-4.1-mini）
       → Rasa → Flask 落库 MySQL → 返回前端
```

| 服务 | 端口 | 说明 |
|---|---|---|
| `web` | 8000 | Flask：登录、游客、聊天代理、历史、管理员 FAQ |
| `rasa` | 5005 | Rasa 3.6，NLU + rules/stories；`ask_kpu` 与 fallback 都汇入 RAG |
| `action_server` | 5055 | Rasa SDK 自定义动作，`action_kpu_rag` |
| `frontend` | 3000 | React（登录 / 聊天 / 历史 / 设置 / 管理员） |
| `db` | 3307→3306 | MySQL 8，初始化脚本在 `templates/db/` |

## 运行

```bash
# 1) 根目录创建 .env
OPENAI_API_KEY=...
FLASK_SECRET=...
DB_HOST=db
DB_USER=root
DB_PASSWORD=
DB_NAME=kpu_chatbot
DB_PORT=3306

# 2) Rasa 模型（团队原仓库带 2026-02-22 的训练产物；本仓库瘦身时移除了 .rasa 缓存与模型文件）
rasa train

# 3) 起全套
docker-compose up --build
```

**知识库不随仓库分发**：`rag_store/index.faiss`（449 MB）与 `meta.pkl`（73,034 条）被 `.gitignore` 排除，需要先跑 `pipeline/` 从抓取到建索引，或从本地备份恢复。没有它们，`action_server` 启动时会报找不到索引。

已知问题：`docker-compose` 的 `db` 初始化脚本只建了 `users` / `conversation_sessions` / `messages`，管理员 FAQ 需要的 `faqs` 表在根目录的 `kpu_chatbotdata.sql` / `kpu_faqs_export.sql` 里，需要手动导入。

## 数据流水线（`pipeline/`）

`pipeline/` 是我在另一个仓库里开发、这里一并收录的抓取与建库脚本，按阶段执行，中间产物在 `out/`：

| 阶段 | 脚本 | 产物 |
|---|---|---|
| 网页抓取 | `crawl_kpu.py`（sitemap + trafilatura） | `out/pages.jsonl`（13,447 页） |
| PDF 抓取 | `crawl_kpu_pdf.py` / `crawl_BC_ED.py` / `crawl_bc_pdf.py` | `kpu_pdf_pages.jsonl`（4,287 页）、`bc_pdf_pages.jsonl`（3,840 页） |
| 清洗切块 | `clean_pages.py` / `chunk_pages.py` / `chunk_kpu_pdf.py` / `chunk_bc*.py` | 800 tokens、120 overlap 的块 |
| 过滤去重 | `filter_*` / `refilter_*` / `reduce_bc_pdf_chunks.py` | 去低质与重复块 |
| 合并 | `merge_all_chunks.py` | `all_chunks.jsonl`（73,034 块） |
| 向量索引 | `build_index_openai.py` | `index.faiss` + `meta.pkl` |

## 技术栈

Python · Rasa 3.6 · Rasa SDK · Flask · MySQL 8 · FAISS · OpenAI（`text-embedding-3-small` / `gpt-4.1-mini`）· React · Docker Compose · BeautifulSoup / trafilatura / PyMuPDF / tiktoken

## 说明

- 课程项目，代码版权归团队；本仓库仅作为个人作品集副本，README 与 `pipeline/` 由我整理。
- 没有公开的在线 demo：RAG 依赖本地 449 MB 索引与 OpenAI Key。需要演示时可录屏或临时部署。
