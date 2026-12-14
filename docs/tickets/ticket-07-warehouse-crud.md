# Ticket #07: Basic Warehouse Product CRUD & Restock

- **Type:** Feature / Full-Stack CRUD
- **Phase:** Part 4 (Complete Warehouse Operations)
- **Priority:** High
- **Status:** `DONE`
- **References:** [db-schema.md](../../wiki/db-schema.md), [api-spec.md](../../wiki/api-spec.md)

---

## 1. เป้าหมาย (Goal)
เพิ่มความสามารถ **CRUD (Create, Read, Update, Delete) + Quick Restock** สำหรับจัดการสินค้าในคลังทั้งฝั่ง Backend และ Frontend เพื่อให้สามารถเพิ่ม SKU ใหม่, เติมสต็อกสินค้าที่หมด (`Out of Stock`), แก้ไขเกณฑ์ `min_threshold`/ราคา, และลบสินค้าที่ยังไม่เคยถูกสั่งซื้อได้

## 2. งานที่ต้องทำ
- [x] **Backend API (`backend/app/schemas.py`, `backend/app/main.py`):**
  - `GET /suppliers` — ดึงรายชื่อ Supplier
  - `POST /products` — เพิ่มสินค้าใหม่ (`201 Created`, กัน SKU ซ้ำ `409 Conflict`, ไม่พบ Supplier `404`)
  - `PATCH /products/{product_id}` — แก้ไขชื่อ, สต็อก, เกณฑ์ขั้นต่ำ, ราคา (`200 OK`, `404`)
  - `POST /products/{product_id}/restock` — เติมสต็อกเพิ่มตามจำนวน `qty` (`200 OK`, `404`)
  - `DELETE /products/{product_id}` — ลบสินค้า (`204 No Content`, กันลบสินค้าที่มี Order อ้างอิงอยู่ `409 Conflict`)
- [x] **Backend Tests (`backend/tests/test_products_crud.py`):** ครอบคลุม Create, Duplicate SKU, Update, Restock, Delete, และ FK Conflict
- [x] **Frontend UI (`ProductModal.tsx`, `InventoryTable.tsx`, `page.tsx`, `api.ts`):**
  - ปุ่ม **+ Add Product** เปิด Modal สร้าง/แก้ไขสินค้า
  - ปุ่ม **`+10`** เติมสต็อกด่วน, ปุ่ม **Edit**, และปุ่ม **Delete** ในแต่ละแถวของตาราง
