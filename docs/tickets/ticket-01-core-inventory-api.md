# Ticket #01: Core Inventory & Order API (SQLite + Atomic Stock Deduction)

- **Type:** Feature
- **Phase:** Part 1 (MVP)
- **Priority:** High
- **Status:** `DONE`
- **References:** [db-schema.md](../../wiki/db-schema.md), [api-spec.md](../../wiki/api-spec.md)

---

## 1. เป้าหมาย (Goal)
สร้างระบบฐานข้อมูลและ REST API พื้นฐานสำหรับเก็บข้อมูลคลังสินค้าและรับคำสั่งซื้อ โดยต้องป้องกันปัญหา **Overselling (ขายเกินสต็อก / สต็อกติดลบ)** ด้วยการตัดสต็อกแบบ Atomic Transaction

## 2. งานที่ต้องทำ (Tasks)
- [x] **Database & Seed Data (`backend/app/db.py`):**
  - สร้างตาราง SQLite 3 ตาราง: `suppliers`, `products`, `orders`
  - เขียนฟังก์ชัน Seed ข้อมูลจำลอง (Supplier 2 เจ้า, สินค้า 5 SKU ที่มีทั้งสต็อกปกติและใกล้ `min_threshold`)
- [x] **Pydantic Schemas (`backend/app/schemas.py`):**
  - `ProductOut`, `OrderCreate`, `OrderOut`
- [x] **REST API (`backend/app/main.py`):**
  - `GET /products` — แสดงรายการสินค้าพร้อม `stock_qty` และ `is_low_stock` (`stock_qty < min_threshold`)
  - `GET /orders/{order_id}` — ดึงรายละเอียดออเดอร์ (ไม่พบคืน `404`)
  - `POST /orders` — ตรวจสอบและตัดสต็อกแบบ Atomic (`WHERE id = ? AND stock_qty >= ?`)
    - สต็อกพอ → ตัดสต็อก + สร้าง Order สถานะ `CONFIRMED` → คืน `201 Created`
    - สต็อกไม่พอ → Rollback + คืน `409 Conflict`
    - ไม่พบสินค้า → คืน `404 Not Found`
- [x] **Unit & API Tests (`backend/tests/test_orders.py`):**
  - สั่งซื้อสำเร็จ (สต็อกลดลงตามจริง)
  - สั่งเกินสต็อก (คืน `409` และสต็อกไม่เปลี่ยน)
  - สั่งสินค้าที่ไม่มีในระบบ (คืน `404`)

## 3. Out of Scope (ยังไม่ทำใน Ticket นี้)
- ยังไม่ต่อ RAG / LLM (`POST /ask`)
- ยังไม่ยิง Webhook ไป n8n จริง (เตรียม field `low_stock_triggered: bool` ใน response ไว้ก่อน)

## 4. เกณฑ์ผ่านงาน (Acceptance Criteria)
- รัน `uvicorn app.main:app` แล้วทดสอบผ่าน Swagger UI (`/docs`) ได้ครบ 3 endpoints
- รัน `pytest` ผ่าน 100% ทุกเคส
- อัปเดตผลการทำงานลง `wiki/log.md`
