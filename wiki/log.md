# Project Decision & Experiment Log

บันทึกแบบ Append-only สำหรับการตัดสินใจเชิงสถาปัตยกรรม, Requirement และผล Benchmark

---

## 2026-12-12 — Project Initialization
- **Decision:** เลือกโดเมน **Smart Warehouse & Order Ops Copilot** เพื่อให้ครอบคลุมทักษะ Full-Stack, SQL/REST API, Webhook/n8n, Hybrid RAG, Eval (RAGAS + Arize Phoenix) และ AI Agent ในโปรเจกต์เดียว
- **Scope Phase 1:** เริ่มจาก Backend (FastAPI + SQLite 3 ตาราง) + Hybrid RAG บนเอกสาร SOP จำลอง + Evaluation 10 ข้อ ก่อนขยายไป n8n และ Frontend
- **Wiki Setup:** สร้างโครงสร้าง LLM Wiki (`index.md`, `architecture.md`, `db-schema.md`, `rag-eval.md`, `log.md`) พร้อมกติกาใน `AGENTS.md`

## 2026-12-13 — Standalone Repo, Ticket #01 & API/DB Specs
- **Repo Split:** แยกโปรเจกต์ออกมาเป็น Repo เดี่ยวที่ `Suchao001/smart-warehouse-ops`
- **Docs Added:** สร้าง `docs/tickets/ticket-01-core-inventory-api.md`, `wiki/api-spec.md`, และเพิ่ม ERD + `CHECK` constraints ใน `wiki/db-schema.md`

## 2026-12-13 — Ticket #01 Implemented (Core Inventory & Order API)
- **Implementation:** สร้าง `backend/app/db.py`, `backend/app/schemas.py`, `backend/app/main.py` (`GET /products`, `GET /orders/{order_id}`, `POST /orders` แบบ Atomic stock deduction)
- **Verification:** เขียน `backend/tests/test_orders.py` รัน `pytest` ผ่าน 6/6 เคส (ครอบคลุม happy path, `low_stock_triggered`, `409 Conflict`, `404 Not Found`, `422 Unprocessable Entity`)

## 2026-12-13 — Ticket #02 Implemented (Hybrid RAG Pipeline & Eval Benchmark)
- **Implementation:** สร้าง `backend/app/rag/` (`loader.py`, `retriever.py`, `reranker.py`, `pipeline.py`), เพิ่ม `POST /rag/ask` ใน `main.py`, และสคริปต์ `backend/scripts/run_eval.py`
- **Verification:** `pytest` ผ่าน 16/16 เคส; รัน `run_eval.py` บน `eval_set.json` 10 ข้อด้วย OpenRouter (`openai/gpt-4o-mini`) ได้ `Hit@3=9/9 (100%)` และ `LLM-Judge Pass=10/10 (100%)` ทั้ง `v1`, `v2`, `v3` (Avg Latency ~1.83–1.95s)

## 2026-12-13 — Ticket #03 Implemented (AI Agent Tool Router & Low-Stock Webhook)
- **Implementation:** เพิ่ม `backend/app/webhook.py` (Non-blocking `BackgroundTasks`), `backend/app/agent/router.py` (`OpsAgentRouter` เลือกระหว่าง `search_sop_rag`, `get_product_stock`, `get_order_status`), `POST /ask` ใน `main.py`, และ `automation/n8n_low_stock_workflow.json`
- **Verification:** `pytest` ผ่าน 23/23 เคส; ทดสอบ Live OpenRouter Tool Calling เลือก `get_product_stock` และ `search_sop_rag` ได้ถูกต้อง

## 2026-12-13 — Ticket #04 Implemented (Next.js + TypeScript Ops Workbench)
- **Implementation:** เพิ่ม `CORSMiddleware` ใน `backend/app/main.py` และสร้าง Next.js App Router + TypeScript + Tailwind UI ใน `frontend/` (`InventoryTable`, `OrderForm`, `CopilotPanel`, `src/lib/api.ts`)
- **Verification:** `pnpm build` ผ่าน 100% (Next.js 16.5.1 + TypeScript) และ `pytest` ผ่าน 23/23 เคส

## 2026-12-14 — Ticket #05 Implemented (OTLP Observability & Portfolio README)
- **Implementation:** เพิ่ม `backend/app/observability.py` (OTLP export สำหรับ Arize Phoenix), ติด `trace_span` ใน `RagPipeline` และ `OpsAgentRouter`, และปรับปรุง `README.md` หน้าแรกให้พร้อมโชว์พอร์ต
- **Verification:** `pytest` ผ่าน 24/24 เคส

## 2026-12-14 — Ticket #06 Implemented (2-Way Telegram Ops Copilot Bot)
- **Implementation:** เพิ่ม `backend/scripts/telegram_bot.py` (Long Polling ผ่าน `getUpdates` → `POST /ask` → `sendMessage`) รองรับการคุยกับ Ops Copilot ผ่าน Telegram โดยไม่ต้องใช้ ngrok/HTTPS
- **Verification:** `pytest` ผ่าน 31/31 เคส (`test_telegram_bot.py` + ชุดเดิมทั้งหมด)

## 2026-12-14 — Ticket #07 Implemented (Warehouse Product CRUD & Restock)
- **Implementation:** เพิ่ม `GET /suppliers`, `POST /products`, `PATCH /products/{id}`, `POST /products/{id}/restock`, `DELETE /products/{id}` ใน FastAPI และเพิ่ม `ProductModal.tsx` + ปุ่ม Add / `+10` Restock / Edit / Delete ใน Next.js UI
- **Verification:** `pytest` ผ่าน 34/34 เคส และ `pnpm build` ผ่าน 100%
