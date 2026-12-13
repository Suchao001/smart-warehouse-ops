# Ticket #03: AI Agent Tool Router & Low-Stock Webhook Automation

- **Type:** Feature / Agent & Automation
- **Phase:** Part 3A (Agent & n8n Integration)
- **Priority:** High
- **Status:** `DONE`
- **References:** [tdd.md](../../tdd.md), [architecture.md](../../wiki/architecture.md), [api-spec.md](../../wiki/api-spec.md)

---

## 1. เป้าหมาย (Goal)
เชื่อมระบบหลังบ้านเข้าด้วยกันให้ทำงานอัตโนมัติได้จริง 2 ส่วน:
1. **Event-driven Webhook:** เมื่อ `POST /orders` ตัดสต็อกแล้วต่ำกว่า `min_threshold` → ยิง `low_stock_alert` แบบ Non-blocking ไปยัง **n8n**
2. **AI Ops Copilot (`POST /ask`):** Agent แยก Intent เองได้ว่าจะเปิด **SOP (RAG)** หรือดึง **ข้อมูลจริงจาก SQLite**

## 2. แผนทำแบบ Micro Steps
- [x] **Micro 3.1 — Non-blocking Low-Stock Webhook (`backend/app/webhook.py`):**
  - ยิง `POST N8N_LOW_STOCK_WEBHOOK_URL` ผ่าน FastAPI `BackgroundTasks` พร้อม timeout 3 วินาที และ error logging (ไม่ทำให้ `POST /orders` ล่มตามถ้า n8n ปิดอยู่)
- [x] **Micro 3.2 — AI Agent Tool Router (`backend/app/agent/router.py`):**
  - ใช้ OpenRouter Tool Calling แยก 3 Tools: `search_sop_rag`, `get_product_stock`, `get_order_status`
- [x] **Micro 3.3 — Unified Copilot Endpoint (`POST /ask`):**
  - เพิ่ม `POST /ask` ใน `main.py` คืน `{ "answer", "tool_used", "citations", "latency_ms" }` + เขียน `pytest`
- [x] **Micro 3.4 — n8n Workflow Export & PR:**
  - เพิ่มไฟล์ `automation/n8n_low_stock_workflow.json` (Webhook → คำนวณ Safety Stock `+20%` เมื่อ `lead_time_days > 10` → Format Draft PO) + อัปเดต `wiki/log.md`

## 3. Out of Scope (ยกไป Ticket #04)
- หน้า Frontend Dashboard (Next.js + TypeScript)

## 4. เกณฑ์ผ่านงาน (Acceptance Criteria)
- รัน `pytest` ผ่าน 100% (ทั้งคำสั่งซื้อ, Webhook non-blocking, RAG และ Agent Tool Routing)
- ทดสอบยิง `POST /ask` ถามทั้ง *"สินค้า SKU-002 เหลือกี่ชิ้น?"* (Tool: `get_product_stock`) และ *"สินค้า CLR- คืนได้ไหม?"* (Tool: `search_sop_rag`) ได้ถูกต้อง
