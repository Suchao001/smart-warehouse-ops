# Ticket #05: OTLP Observability (Arize Phoenix) & Portfolio README

- **Type:** Feature / Observability & Documentation
- **Phase:** Part 4 (Production Polish)
- **Priority:** Medium
- **Status:** `DONE`
- **References:** [tdd.md](../../tdd.md), [rag-eval.md](../../wiki/rag-eval.md)

---

## 1. เป้าหมาย (Goal)
ติด OpenTelemetry OTLP Tracing (ส่งเข้า Arize Phoenix ได้ทันที) ลงใน RAG และ AI Agent พร้อมปรับปรุง `README.md` หน้าแรกของ Repo ให้พร้อมใช้เป็น Portfolio / Pitch สมัครงาน

## 2. งานที่ต้องทำ
- [x] **OTLP Tracing (`backend/app/observability.py`):**
  - สร้าง `configure_tracing()` และ `trace_span()` ส่ง OTLP spans ไปยัง `PHOENIX_COLLECTOR_ENDPOINT` (และทำงานแบบ No-op ปลอดภัยเมื่อไม่ได้เปิด Collector)
- [x] **Instrument RAG & Agent:**
  - ติด `trace_span` ใน `RagPipeline.ask` (`rag.ask`, `rag.retrieve`, `rag.llm.generate`) และ `OpsAgentRouter.ask` (`agent.ask`, `agent.route`, `agent.tool`, `agent.synthesize`)
- [x] **Tests (`backend/tests/test_observability.py`):** ทดสอบ `trace_span`
- [x] **Portfolio `README.md`:** เพิ่ม Architecture Diagram, Engineering Highlights, ตาราง Benchmark `v1–v3`, และคู่มือ Quickstart ครบทุกส่วน
