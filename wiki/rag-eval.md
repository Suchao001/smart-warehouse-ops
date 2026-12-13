# RAG Pipeline & Evaluation

## 1. Pipeline Design (Evolution Plan)
1. **v1 — Naive Baseline:** Fixed-size Chunking + Dense Vector Search อย่างเดียว
2. **v2 — Hybrid Search:** Dense Vector + BM25 Keyword Search (รวมคะแนนด้วย Reciprocal Rank Fusion: RRF) เพื่อจับรหัส SKU / ศัพท์เฉพาะคลังสินค้าได้แม่นขึ้น
3. **v3 — Hybrid + Reranker:** ดึง Top-K (เช่น 15 chunks) แล้วคัดเหลือ Top-3 ด้วย Cross-Encoder Reranker + บังคับตอบพร้อม Citation `[source_file]`

## 2. Observability & Evaluation Stack
- **Tracing:** **Arize Phoenix** — เก็บ Spans ของ `Retriever`, `Reranker`, และ `LLM Generation` เพื่อดู Latency และ Debug Context ที่ดึงมาผิด
- **Evaluation Dataset:** `data/eval/eval_set.json` (เริ่มต้น 10 ข้อ ครอบคลุม Policy, ตัวเลขเงื่อนไข, และ Negative Case ที่ไม่มีในเอกสาร)
- **Metrics (RAGAS):**
  - `Context Recall` (ดึงเนื้อหาที่ถูกต้องมาครบไหม)
  - `Faithfulness` (คำตอบอ้างอิงจาก Context จริง ไม่ Hallucinate)
  - `Answer Relevancy` (ตอบตรงคำถามไหม)
  - `Avg Latency (s)` & `Estimated Token Cost`

## 3. Benchmark Results (Measured on `data/eval/eval_set.json`, `openai/gpt-4o-mini` via OpenRouter)
| Version | Hit@3 (Positive 9 ข้อ) | LLM-Judge Pass (10 ข้อ) | Avg Latency (s) | Notes |
| --- | --- | --- | --- | --- |
| `v1` (Vector / CharNgram) | `9/9 (100%)` | `10/10 (100%)` | `1.95s` | Baseline |
| `v2` (Hybrid BM25 + Vector RRF) | `9/9 (100%)` | `10/10 (100%)` | `1.86s` | BM25 + Vector |
| `v3` (Hybrid + Rerank) | `9/9 (100%)` | `10/10 (100%)` | `1.83s` | Production candidate |

> **Engineering Note:** บนชุด SOP จำลอง 9 chunks ทั้ง 3 โหมดทำคะแนนได้ 100% เท่ากัน แต่ในการทดสอบคำถามภาษาพูดของพนักงานใหม่ (*"บ่าย 3"*, *"6 หมื่น"*) พบว่า `top-1` ของ `CharNgramEmbedder` หลุดไป 3/4 ข้อ (รอดเพราะ `top_k=3`) — ในเฟสถัดไปสามารถเสียบ Semantic Embedding แท้ๆ หรือ Query Rewriter ผ่าน `Embedder` protocol ได้ทันที
