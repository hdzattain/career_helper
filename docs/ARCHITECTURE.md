# Architecture / 架构说明

Bilingual deep-dive. The poster (`docs/architecture/*.pdf|png`) is the visual companion to this document.

## 1. Principles / 原则

1. **Memory-first 记忆优先** — every stage writes to a single SQLite store, so progress is always recoverable and visible. The agent is stateless; the store is the truth.
2. **Offline-first 离线优先** — core is stdlib-only and runs with deterministic stubs; LLM/credentials are enhancements, never hard requirements. This keeps the system testable and cheap to operate.
3. **Hybrid by channel 按渠道混合** — autonomy is a per-channel choice (`auto` / `human_in_loop` / `off`). Low-risk channels (email) can act; high-risk ones (Boss/WeChat) always pass a human gate.
4. **Adapters degrade gracefully 优雅降级** — a missing API key disables a channel, it never crashes the loop.

## 2. Layers / 分层

### L1 Ingestion 渠道接入 — `adapters/`
`BaseAdapter.search()` returns normalized `JobPosting`s; `send()` performs outreach. Implementations: `mock` (offline), `headhunter` (SMTP), `boss` (mcp-bosszp), `mcp_jobs` (Liepin/Zhilian/51job), `jobstreet` (Apify HK+SEA), `offertoday` (manual). New channels = one subclass.

### L2 Services 核心服务 — `services/`
- **Matcher** — deterministic 0–100 score from salary-fit (drives the $150k goal), location, direction keywords, skill overlap, and avoid-keywords. Recommends a résumé variant.
- **ResumeTailor** — selects one of three bases and tailors it to the JD (LLM rewrite when online; rule-based focus + gap notes offline). Emits markdown + unified diff.
- **InterviewBank** — loads your personal Q&A (Agent/RAG), supports topic/company/keyword retrieval, and generates company-specific sets.
- **ProjectBootstrapper** — scaffolds a new portfolio repo (quant/llm/infra template) to fill a JD gap — the `fresh_strategy` pattern, productized.
- **CompanyResearch** — pluggable web/LLM enrichment feeding prep & outreach.

### L3 Memory 记忆 — `core/store.py`
SQLite tables: `jobs, matches, applications, contacts, questions, actions, events, kv`. JSON payload columns keep it flexible. A vector store (FAISS/Qdrant) is the documented next step for semantic JD/question retrieval.

### L4 Orchestrator 编排 — `agent/`
`Orchestrator.run_pipeline()` = discover → score_all → shortlist → tailor_for → outreach. `Policy.decide(channel, kind)` returns `EXECUTE | QUEUE | SKIP` from channel mode + daily rate limit, with hard overrides forcing greet/leave-WeChat to the human queue. Queued items become `ActionItem`s; `approve()/reject()` resolve them.

### L5 Surfaces 交互 — `cli.py`, `api/`, `mcp/`
CLI (argparse, stdlib), FastAPI dashboard (the progress board with approve/reject buttons), and an MCP server exposing every capability as a tool for Claude Desktop.

## 3. Data flow / 数据流

```
adapter.search ─► JobPosting ─► Matcher.score ─► MatchResult ─► shortlist
   └─► ResumeTailor.tailor ─► data/tailored/*.md
   └─► Orchestrator.outreach ─► Policy.decide ─┬─ EXECUTE ─► adapter.send ─► Contact
                                               └─ QUEUE  ─► ActionItem(pending) ─► approve ─► adapter.send
every step ─► store.log_event  (visible on the dashboard / `status`)
```

## 4. LLM 预算 / budget
`llm/client.py` is OpenAI-compatible (`LLM_BASE_URL/API_KEY/MODEL`). The orchestrator is the single caller, making it the natural place for a **budget governor** to cap the $1000/day spend (token accounting + daily ceiling) — see roadmap P1.

## 5. Extension points / 扩展点
- **New channel**: subclass `BaseAdapter`, add to `adapters/__init__.build_adapters` + `channels.yaml`.
- **Vector recall**: back `InterviewBank.search` / JD match with FAISS/Qdrant.
- **Multi-agent (P2)**: split Orchestrator into scout/matcher/writer/negotiator agents sharing the same store.
- **Outcome learning (P3)**: feed interview/offer results back into Matcher weights and résumé emphasis.
