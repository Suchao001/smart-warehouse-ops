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

## 3. Benchmark Results
| Version | Context Recall | Faithfulness | Answer Relevancy | Avg Latency (s) | Notes |
| --- | --- | --- | --- | --- | --- |
| `v1` (Naive) | *TBD* | *TBD* | *TBD* | *TBD* | Baseline |
| `v2` (Hybrid) | *TBD* | *TBD* | *TBD* | *TBD* | BM25 + Vector |
| `v3` (Hybrid + Rerank) | *TBD* | *TBD* | *TBD* | *TBD* | Production candidate |
