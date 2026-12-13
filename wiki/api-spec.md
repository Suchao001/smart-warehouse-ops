# REST API & Webhook Specification

Base URL (Local): `http://localhost:8000`  
Interactive Docs: `http://localhost:8000/docs` (Swagger UI)

---

## Part 1: Core Inventory & Order Endpoints (Ticket #01)

### 1. `GET /products`
ดึงรายการสินค้าทั้งหมดในคลัง พร้อมสถานะว่าสต็อกต่ำกว่าเกณฑ์หรือไม่

- **Response `200 OK`:**
```json
[
  {
    "id": 1,
    "sku": "SKU-001",
    "name": "Wireless Barcode Scanner",
    "stock_qty": 15,
    "min_threshold": 10,
    "unit_price": 1250.0,
    "supplier_id": 1,
    "is_low_stock": false
  }
]
```

### 2. `GET /orders/{order_id}`
ดึงรายละเอียดออเดอร์ตาม `order_id`

- **Path Parameter:** `order_id` (integer)
- **Response `200 OK`:**
```json
{
  "id": 1,
  "customer_name": "บริษัท เอ บี ซี จำกัด",
  "product_id": 1,
  "qty": 6,
  "status": "CONFIRMED",
  "created_at": "2026-12-13T12:00:00",
  "low_stock_triggered": true
}
```
- **Error `404 Not Found`:** `{ "detail": "Order not found" }`

### 3. `POST /orders`
สร้างคำสั่งซื้อใหม่และตัดสต็อกแบบ **Atomic Transaction** (`WHERE id = ? AND stock_qty >= ?`)

- **Request Body:**
```json
{
  "customer_name": "บริษัท เอ บี ซี จำกัด",
  "product_id": 1,
  "qty": 6
}
```
  - Validation: `qty` ต้อง `>= 1` (`422 Unprocessable Entity` หากน้อยกว่า 1)
- **Response `201 Created`:** คืนข้อมูล Order พร้อม `low_stock_triggered` (`true` เมื่อหลังตัดแล้ว `stock_qty < min_threshold`)
- **Error `404 Not Found`:** ไม่พบ `product_id` ในระบบ
- **Error `409 Conflict`:** `{ "detail": "Insufficient stock" }` (สต็อกไม่พอ — ไม่มีการตัดสต็อก)

---

## Part 2 & 3: Planned Endpoints (Future Tickets)

### 4. `POST /ask` (AI Ops Copilot)
- รับคำถามภาษาธรรมชาติ → Agent Router แยกเรียก `search_sop_rag` หรือ `get_product_stock` / `get_order_status`
- คืนคำตอบพร้อม `citations` (ชื่อไฟล์ SOP) หรือ `tool_used`

### 5. Outbound Webhook: `low_stock_alert` (to n8n)
ยิงแบบ Non-blocking เมื่อ `POST /orders` ทำให้ `stock_qty < min_threshold`:
```json
{
  "event": "low_stock_alert",
  "sku": "SKU-001",
  "product_name": "Wireless Barcode Scanner",
  "current_qty": 9,
  "min_threshold": 10,
  "supplier_email": "supply@example.com",
  "lead_time_days": 12
}
```
