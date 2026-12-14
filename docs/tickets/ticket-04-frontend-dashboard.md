# Ticket #04: Frontend Ops Dashboard (Next.js + TypeScript)

- **Type:** Feature / Frontend
- **Phase:** Part 3B (Full-Stack Integration)
- **Priority:** High
- **Status:** `DONE`
- **References:** [tdd.md](../../tdd.md), [api-spec.md](../../wiki/api-spec.md)

---

## 1. เป้าหมาย (Goal)
สร้างหน้าเว็บ **Warehouse & Order Ops Workbench** ด้วย Next.js (App Router) + TypeScript + Tailwind CSS + `lucide-react` เชื่อมต่อกับ FastAPI Backend (`GET /products`, `POST /orders`, `POST /ask`)

## 2. งานที่ต้องทำ
- [x] **Backend CORS (`backend/app/main.py`):** เปิด `CORSMiddleware` สำหรับ `http://localhost:3000`
- [x] **API Client & Types (`frontend/src/lib/api.ts`):** TypeScript interfaces ตรงกับ Pydantic schemas (`ProductOut`, `OrderCreate`, `OrderOut`, `AgentAskResponse`)
- [x] **Ops Workbench UI (`frontend/src/app/page.tsx` + components):**
  - **Inventory Table:** แสดง SKU, ชื่อสินค้า, สต็อก (`tabular-nums`), เกณฑ์ขั้นต่ำ, ราคา, และสถานะ `Normal` / `Low Stock`
  - **Quick Order Form:** สร้างออเดอร์ (`POST /orders`), อัปเดตตารางสต็อกทันที, และแสดงแจ้งเตือนเมื่อ `low_stock_triggered === true` หรือ error `409 Insufficient stock`
  - **Ops Copilot Panel:** แชทถาม `POST /ask` พร้อมป้าย `tool_used` (`get_product_stock`, `get_order_status`, `search_sop_rag`) และ `citations`
- [x] **Verification:** รัน `pnpm build` และ `pytest` ผ่าน 100%
