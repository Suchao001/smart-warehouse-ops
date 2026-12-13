# Project Decision & Experiment Log

บันทึกแบบ Append-only สำหรับการตัดสินใจเชิงสถาปัตยกรรม, Requirement และผล Benchmark

---

## 2026-12-12 — Project Initialization
- **Decision:** เลือกโดเมน **Smart Warehouse & Order Ops Copilot** เพื่อให้ครอบคลุมทักษะ Full-Stack, SQL/REST API, Webhook/n8n, Hybrid RAG, Eval (RAGAS + Arize Phoenix) และ AI Agent ในโปรเจกต์เดียว
- **Scope Phase 1:** เริ่มจาก Backend (FastAPI + SQLite 3 ตาราง) + Hybrid RAG บนเอกสาร SOP จำลอง + Evaluation 10 ข้อ ก่อนขยายไป n8n และ Frontend
- **Wiki Setup:** สร้างโครงสร้าง LLM Wiki (`index.md`, `architecture.md`, `db-schema.md`, `rag-eval.md`, `log.md`) พร้อมกติกาใน `AGENTS.md`
