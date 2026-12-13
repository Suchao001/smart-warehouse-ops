# AGENTS.md — AI Coding Agent Instructions

ไฟล์นี้กำหนดบริบท กติกา และมาตรฐานการทำงานสำหรับ AI Coding Agents (เช่น Claude Code, Codex, Cursor, Antigravity) ที่เข้ามาช่วยพัฒนาโปรเจกต์ `smart-warehouse-ops`

---

## 1. Project Context
- **Goal:** สร้างระบบ Smart Warehouse & Order Ops Copilot ที่แสดงทักษะระดับ Production (Full-stack, DB/REST API, Webhook/n8n, Hybrid RAG, Evaluation/Observability, AI Agent)
- **Owner:** Suchao Morporgu
- **Language:** สื่อสารกับผู้ใช้เป็น **ภาษาไทย** (ชื่อตัวแปร/โค้ด/คอมเมนต์เทคนิคใช้ภาษาอังกฤษตามมาตรฐาน)

## 2. Tech Stack
- **Backend & AI:** Python 3.11+, FastAPI, SQLite (หรือ PostgreSQL), Hybrid Search (BM25 + Vector), Reranker, Arize Phoenix, RAGAS
- **Automation:** Webhook + n8n
- **Frontend:** Next.js / React + TypeScript

## 3. LLM Wiki Maintenance Rules (สำคัญ)
โปรเจกต์นี้ใช้ระบบ **LLM Wiki** ในโฟลเดอร์ `wiki/` เป็น Single Source of Truth:
1. **Before coding:** อ่าน `wiki/index.md` และหน้าที่เกี่ยวข้องก่อนเริ่มแก้งานใหญ่ทุกครั้ง
2. **After changes:** เมื่อมีการเปลี่ยน DB Schema, เพิ่ม API Endpoint, ปรับ RAG Pipeline หรือได้ผล Benchmark ใหม่ **ต้องอัปเดต `wiki/` ทันที**
3. **Log every milestone:** บันทึกการเปลี่ยนแปลงสำคัญหรือผลการทดลองแบบย่อลงใน `wiki/log.md` (Append-only, ใส่วันที่เสมอ)

## 4. Engineering & Quality Standards
- **Keep steps small:** แบ่งงานเป็นก้าวเล็กๆ ที่รันทดสอบได้ทันที อย่าสร้างโค้ดเกินความจำเป็นของเฟสปัจจุบัน
- **No silent assumptions:** ถ้า Requirement คลุมเครือ ให้ถามหรือบันทึกสมมติฐานไว้ใน `wiki/log.md`
- **Eval-driven RAG:** ห้ามปรับ Chunking, Prompt หรือ Retriever โดยไม่วัดผลเทียบกับ `data/eval/eval_set.json`
- **API & DB Safety:** ใช้ Parameterized Queries เสมอ, validate input ด้วย Pydantic, และแยก secrets ไว้ใน `.env` (ห้าม commit `.env`)
