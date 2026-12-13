# Ticket #02: Hybrid RAG Pipeline, Tracing & Evaluation Benchmark

- **Type:** Feature / AI Pipeline
- **Phase:** Part 2 (Production RAG & Eval)
- **Priority:** High
- **Status:** `DONE`
- **References:** [tdd.md](../../tdd.md), [rag-eval.md](../../wiki/rag-eval.md), [eval_set.json](../../data/eval/eval_set.json)

---

## 1. เป้าหมาย (Goal)
สร้างระบบค้นหาและตอบคำถามจากเอกสาร SOP (`data/sop/*.md`) ที่ **วัดผลเทียบก่อน-หลังได้จริง** (`v1` Naive → `v2` Hybrid Search → `v3` Hybrid + Reranker) พร้อม Citation อ้างอิงไฟล์ และ Tracing ด้วย **Arize Phoenix**

## 2. งานที่ต้องทำ (Tasks)
- [x] **Document Loader & Chunker (`backend/app/rag/loader.py`):**
  - อ่านไฟล์ `.md` จาก `data/sop/` และแบ่ง Chunk ตามหัวข้อ (Markdown-aware) พร้อมเก็บ metadata (`source`, `section`)
- [x] **Multi-Mode Retriever (`backend/app/rag/retriever.py`):**
  - `v1`: Vector Search (Baseline)
  - `v2`: Hybrid Search (BM25 + Vector รวมอันดับด้วย Reciprocal Rank Fusion: RRF)
  - `v3`: Hybrid Search + Reranker (`backend/app/rag/reranker.py` คัด Top-3 chunks ที่ตรงที่สุด)
- [x] **Generation & Guard (`backend/app/rag/pipeline.py`):**
  - เชื่อม OpenRouter API ตอบพร้อม Citation `[source_file]` และปฏิเสธเมื่อคำถามอยู่นอกเหนือเอกสาร SOP (รองรับ `eval_10`)
- [x] **API Endpoint (`backend/app/main.py`):**
  - เพิ่ม `POST /rag/ask` รับ `{ "question": "...", "mode": "v3" }` แล้วคืนคำตอบ, `citations`, `latency_ms`
- [x] **Benchmark & Unit Tests:**
  - `backend/scripts/run_eval.py`: รัน `data/eval/eval_set.json` 10 ข้อ เทียบ `v1` vs `v2` vs `v3` ด้วย LLM-as-a-Judge แล้วบันทึกตารางผลลง `wiki/rag-eval.md`
  - `backend/tests/test_rag_*.py`: ทดสอบ Chunker, Retriever, Reranker และ Pipeline ผ่าน 100% แบบ Offline

## 3. Out of Scope (ยังไม่ทำใน Ticket นี้)
- ยังไม่ทำ AI Agent Tool Router แยกถาม SQL API vs RAG (ยกไป **Ticket #03**)
- ยังไม่ต่อ n8n Webhook (ยกไป **Ticket #03**)

## 4. เกณฑ์ผ่านงาน (Acceptance Criteria)
- รัน `pytest` ผ่าน 100% ทั้ง `test_orders.py` และ `test_rag.py`
- รัน `run_eval.py` ได้ตารางเปรียบเทียบ `v1` vs `v2` (และ `v3`) บันทึกลง [wiki/rag-eval.md](../../wiki/rag-eval.md)
- อัปเดตผลการทำงานลง [wiki/log.md](../../wiki/log.md)
