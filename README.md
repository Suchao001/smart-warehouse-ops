# Smart Warehouse & Order Ops Copilot

An end-to-end **Warehouse & Order Operations** system combining **FastAPI + SQLite (Atomic Inventory)**, **Hybrid RAG + Evaluation**, **AI Agent Tool Routing**, **n8n Webhook Automation**, and a **Next.js + TypeScript** Ops Workbench.

## Why This Project
Warehouse & sales teams frequently run into three operational bottlenecks:
1. **Overselling & Stock Discrepancies:** Concurrent orders can drive inventory negative without atomic checks.
2. **Delayed Reordering:** Teams discover stockouts too late when supplier lead times are 10+ days.
3. **Unverified AI Answers:** Naive Vector RAG misses exact SKU/policy codes (`CLR-`, `EXP-`, `5%`) and lacks quantitative evaluation or tracing.

## System Architecture

```mermaid
flowchart LR
    U[Ops Staff] --> FE[Next.js + TypeScript Workbench]
    FE --> API[FastAPI Backend]
    API -->|Atomic SQL Check| DB[(SQLite: suppliers, products, orders)]
    API -->|stock_qty < min_threshold| WH[Background Webhook]
    WH --> N8N[n8n: Safety Stock + Draft PO]
    API --> AG[AI Agent Tool Router]
    AG -->|Live Stock / Order| DB
    AG -->|Policy / SOP| RAG[Hybrid RAG: BM25 + Vector + Reranker]
    RAG --> OTEL[OTLP Traces -> Arize Phoenix]
```

## Key Engineering Highlights
- **Atomic Stock Deduction (`POST /orders`):** Uses single-statement SQL (`WHERE id = ? AND stock_qty >= ?`) + `CHECK (stock_qty >= 0)` to return `409 Conflict` on overselling.
- **Resilient Event-Driven Webhook:** `BackgroundTasks` dispatches `low_stock_alert` to **n8n** (`automation/n8n_low_stock_workflow.json`) with a 3s timeout so orders never fail if n8n is offline.
- **Hybrid RAG Pipeline (`v1 → v2 → v3`):** Combines Thai/EN mixed tokenization (`BM25Okapi`) + Vector similarity via Reciprocal Rank Fusion (`RRF`) + Stage-2 `LexicalOverlapReranker` with source citations and out-of-scope refusal.
- **AI Agent Tool Router (`POST /ask`):** OpenRouter tool-calling routes between live SQLite queries (`get_product_stock`, `get_order_status`) and `search_sop_rag`.
- **Observability:** OpenTelemetry OTLP spans (`rag.ask`, `rag.retrieve`, `rag.llm.generate`, `agent.ask`, `agent.route`, `agent.tool`) ready for **Arize Phoenix**.

## RAG Evaluation Benchmark (`data/eval/eval_set.json`)
Measured on 10 test cases (9 in-scope SOP queries + 1 out-of-scope refusal) with `openai/gpt-4o-mini` via OpenRouter:

| Version | Hit@3 (Positive 9) | LLM-Judge Pass (10) | Avg Latency |
| --- | --- | --- | --- |
| `v1` (Vector / CharNgram) | `9/9 (100%)` | `10/10 (100%)` | `1.95s` |
| `v2` (Hybrid BM25 + Vector RRF) | `9/9 (100%)` | `10/10 (100%)` | `1.86s` |
| `v3` (Hybrid + Reranker) | `9/9 (100%)` | `10/10 (100%)` | `1.83s` |

## Quickstart

### 1. Backend (FastAPI + RAG + Agent)
```bash
cd backend
cp .env.example .env   # Add OPENROUTER_API_KEY
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
PYTHONPATH=. .venv/bin/uvicorn app.main:app --reload
```
Swagger UI: `http://127.0.0.1:8000/docs`

### 2. Frontend (Next.js + TypeScript)
```bash
cd frontend
pnpm install
pnpm dev
```
Workbench UI: `http://localhost:3000`

### 3. Tests & Evaluation
```bash
cd backend
PYTHONPATH=. .venv/bin/pytest -v
PYTHONPATH=. .venv/bin/python scripts/run_eval.py
```

### 4. n8n Automation & Arize Phoenix (Optional)
- **n8n:** Import `automation/n8n_low_stock_workflow.json` into n8n (`http://localhost:5678`) and activate.
- **Arize Phoenix:** Run `phoenix serve` and set `PHOENIX_COLLECTOR_ENDPOINT=http://localhost:6006/v1/traces` in `backend/.env`.

## Project Documentation
- [Technical Design Document (tdd.md)](./tdd.md)
- [LLM Wiki Index](./wiki/index.md)
- [Development Tickets (Ticket #01 – #05)](./docs/tickets/README.md)
