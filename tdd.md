# Technical Design Document: Smart Warehouse & Order Ops Copilot

## 1. เรากำลังแก้ปัญหาอะไร? (Problem Statement)
ในงานปฏิบัติการคลังสินค้าและฝ่ายขาย (Warehouse & Sales Operations) พนักงานมักเจอปัญหา 3 ส่วนหลัก:
1. **ข้อมูลกระจัดกระจาย:** ต้องสลับหน้าจอระหว่างระบบสต็อก/ออเดอร์ กับเอกสารคู่มือ SOP (เช่น เกณฑ์รับของ, Cut-off เวลาส่ง, เงื่อนไขคืนสินค้า) ทำให้ตอบคำถามช้าและผิดพลาดง่าย
2. **รู้ตัวช้าเมื่อสต็อกใกล้หมด:** ขาดระบบแจ้งเตือนอัตโนมัติแบบ Real-time เมื่อสินค้าต่ำกว่า `min_threshold` ทำให้เกิดปัญหาของขาดสต็อก (Stockout)
3. **AI ตอบมั่วและวัดผลไม่ได้ (ในมุมระบบ AI):** การใช้ LLM/RAG แบบ Naive มักค้นหารหัส SKU หรือตัวเลขเงื่อนไขไม่เจอ และไม่มีตัววัดผลเชิงปริมาณ (Evaluation & Tracing) เพื่อยืนยันคุณภาพก่อนขึ้น Production

โปรเจกต์นี้สร้างระบบจำลองขนาดย่อมเพื่อแก้ปัญหาทั้ง 3 ส่วน พร้อมใช้เป็นต้นแบบฝึกปฏิบัติและนำเสนอ (Pitch) ทักษะ Full-Stack, Workflow Automation และ Production RAG

## 2. ใครใช้? (User Persona & Target Audience)
- **Warehouse / Ops Staff:** ตรวจสอบสต็อก, บันทึก/เช็กสถานะออเดอร์, และถามข้อกำหนด SOP ผ่านแชท Copilot
- **Procurement / Inventory Planner:** รับการแจ้งเตือนสต็อกต่ำอัตโนมัติพร้อม Draft ใบสั่งซื้อ (PO)
- **Developer / Interviewer (ผู้ประเมินพอร์ต):** ตรวจสอบสถาปัตยกรรมระบบ, API, Workflow, และผล Benchmark ของ RAG (RAGAS + Arize Phoenix)

## 3. ระบบต้องทำอะไร? (System Requirements)
1. **Part 1 — Core ERP Backend & Database:**
   - จัดการข้อมูล `suppliers`, `products`, `orders` ใน SQLite
   - มี REST API สำหรับดูสต็อก, ดูออเดอร์, และสร้างออเดอร์ (`POST /orders`) ที่ตัดสต็อกแบบ Atomic (ห้ามสต็อกติดลบ)
2. **Part 2 — Hybrid RAG & Production Evaluation:**
   - ค้นหาเอกสาร SOP ใน `data/sop/*.md` ด้วย Hybrid Search (BM25 + Dense Vector) + Reranker และตอบพร้อม Citation `[source_file]`
   - แสดง Trace การทำงานแต่ละขั้น (Retriever → Reranker → LLM) ด้วย **Arize Phoenix**
   - รันประเมินคุณภาพด้วย **RAGAS** เทียบ `v1 (Naive)` → `v2 (Hybrid)` → `v3 (Hybrid + Rerank)` บน `data/eval/eval_set.json`
3. **Part 3 — AI Agent Routing & Workflow Automation:**
   - Agent แยก Routing ได้: คำถามนโยบาย → ใช้ RAG; คำถามสต็อก/ออเดอร์ → เรียก REST API / SQL Tool
   - เมื่อตัดสต็อกแล้ว `stock_qty < min_threshold` → ยิง Webhook ไปยัง **n8n** เพื่อแจ้งเตือนและสร้าง Draft PO
4. **Part 4 — Frontend Ops Dashboard:**
   - หน้า Dashboard แสดงตารางสต็อก/ออเดอร์ และช่องแชท Ops Copilot

## 4. Tech Stack & Dependencies
- **Backend:** Python 3.11+, FastAPI (`>=0.115.0`), Uvicorn, Pydantic (`>=2.9.0`), SQLite (`sqlite3` / SQLAlchemy)
- **RAG & Retrieval:** `rank-bm25`, `numpy`, Dense Embeddings + LLM API (OpenAI หรือ Gemini)
- **Observability & Evaluation:** `arize-phoenix`, `openinference-instrumentation-openai`, `ragas`
- **Workflow Automation:** n8n (Webhook trigger + Notification / Draft PO flow)
- **Frontend (Phase 3):** Next.js / React + TypeScript

## 5. Technical Workflow & Data Flow

```mermaid
flowchart TD
    U[Ops Staff / User] -->|1. ถามคำถามหรือสั่งงาน| AG[AI Ops Agent / Router]
    AG -->|คำถามนโยบาย SOP| RAG[Hybrid RAG: BM25 + Vector + Reranker]
    RAG -->|เก็บ Trace| PHX[Arize Phoenix]
    RAG -->|คำตอบพร้อม Citation| U

    AG -->|เช็กสต็อก / ออเดอร์| API[FastAPI REST API]
    U -->|2. สร้างออเดอร์ POST /orders| API
    API -->|Atomic Check & Deduct| DB[(SQLite: products, orders, suppliers)]
    API -->|stock_qty < min_threshold| WH[Webhook: low_stock_alert]
    WH --> N8N[n8n Workflow: Alert + Draft PO]
```

## 6. Data Schema & Type Definitions

### SQLite Tables
- **`suppliers`**: `id` (PK), `name` (TEXT), `contact_email` (TEXT), `lead_time_days` (INTEGER)
- **`products`**: `id` (PK), `sku` (TEXT UNIQUE), `name` (TEXT), `stock_qty` (INTEGER), `min_threshold` (INTEGER), `unit_price` (REAL), `supplier_id` (FK → `suppliers.id`)
- **`orders`**: `id` (PK), `customer_name` (TEXT), `product_id` (FK → `products.id`), `qty` (INTEGER), `status` (TEXT: `PENDING` | `CONFIRMED` | `SHIPPED` | `CANCELLED`), `created_at` (DATETIME)

### Key API / Webhook Payloads
```json
// POST /orders Request
{ "customer_name": "บริษัท ก ข ค", "product_id": 1, "qty": 5 }

// Webhook: low_stock_alert Payload
{
  "event": "low_stock_alert",
  "sku": "SKU-001",
  "product_name": "Widget A",
  "current_qty": 3,
  "min_threshold": 10,
  "supplier_email": "supply@example.com",
  "lead_time_days": 12
}
```

## 7. ขอบเขตการทำงาน (Scope Boundaries)
### ✅ สิ่งที่จะทำในเฟสนี้ (MVP Boundary — Part 1 & Part 2)
- สร้าง Database SQLite + Seed Mock Data (`suppliers`, `products`, `orders`)
- สร้าง FastAPI 3–4 endpoints หลัก (`GET /products`, `GET /orders/{id}`, `POST /orders`, `POST /ask`)
- ทำ Hybrid RAG บน `data/sop/*.md` (v1 → v2 → v3) พร้อม Citation
- ติดตั้ง Arize Phoenix Tracing และรัน RAGAS Benchmark บน `data/eval/eval_set.json` 10 ข้อ

### ❌ สิ่งที่ไม่ทำในเฟสนี้ (Out of Scope / Future Work)
- ระบบ Authentication / Login / Multi-tenant RBAC เต็มรูปแบบ
- การเชื่อมต่อ ERPNext / Odoo จริง (ใช้ Mock SQLite แทน)
- Frontend UI เต็มรูปแบบ (เลื่อนไปทำใน Phase 3 หลัง Backend & Eval นิ่ง)
- การส่ง Email/PO จริงออกไปหา Supplier (ใช้ Webhook log / n8n test channel แทน)

## 8. ถ้าพังจะพังตรงไหน? (Failure Points & Edge Cases)
1. **Race Condition ตอนตัดสต็อก:** สั่งซื้อพร้อมกัน 2 ออเดอร์แล้วสต็อกติดลบ → **วิธีรับมือ:** ใช้ SQL Transaction + เงื่อนไข `WHERE id = ? AND stock_qty >= ?`
2. **Webhook ปลายทาง (n8n) ล่มหรือช้า:** ทำให้ `POST /orders` ค้างหรือพังตาม → **วิธีรับมือ:** ยิง Webhook แบบ Non-blocking (BackgroundTasks) + ตั้ง Timeout สั้นๆ และ Log ความผิดพลาดแทนการ Rollback ออเดอร์
3. **RAG หา Keyword เฉพาะทางไม่เจอ (เช่น `EXP-`, `CLR-`, `5%`):** → **วิธีรับมือ:** ใช้ Hybrid Search (BM25 + Vector) แทน Vector อย่างเดียว
4. **LLM Hallucinate เมื่อถามเรื่องนอก SOP (เช่น `eval_10`):** → **วิธีรับมือ:** บังคับ System Prompt ให้ตอบว่าไม่พบข้อมูลหาก Score ต่ำกว่าเกณฑ์ และตรวจ `Faithfulness` ด้วย RAGAS

## 9. สิ่งที่ยังไม่รู้ชัดเจน (Known Unknowns)
- **LLM & Embedding Provider:** จะใช้ API ของ OpenAI, Gemini หรือ Local Model (Ollama) เป็นตัวหลักในการรัน RAG และ RAGAS? (ต้องเลือกก่อนเริ่มเขียนโค้ด Part 2)
- **n8n Environment:** จะรัน n8n บน Docker Local หรือใช้ Mock Webhook Receiver ทดสอบก่อนในเฟสแรก?

## 10. Scale & Performance Limits
- **Dataset:** Mock SOP 3–10 ไฟล์ (< 100 KB), สินค้าจำลอง ~10–50 รายการ
- **Latency Target:** REST API < 100 ms; RAG Pipeline < 3–5 วินาทีต่อคำถาม
- **Evaluation Set:** 10–30 ข้อสำหรับ Regression Test ในการพัฒนา

## 11. ผลลัพธ์สุดท้ายที่คาดหวัง (Expected Outcomes & Acceptance Criteria)
- รัน `pytest` ผ่าน 100% สำหรับ Logic ตัดสต็อกและป้องกันสต็อกติดลบ
- รันสคริปต์ Evaluation บน `data/eval/eval_set.json` แล้วได้ตารางเปรียบเทียบ `v1` vs `v2/v3` บันทึกลง [wiki/rag-eval.md](file:///Users/suchao/Desktop/self-improvement/study/vault/Projects/smart-warehouse-ops/wiki/rag-eval.md)
- มี Trace ใน Arize Phoenix และภาพ/Diagram พร้อมใช้ Pitch โครงสร้างระบบครบทั้ง Business Flow, Backend, Automation และ AI Evaluation
