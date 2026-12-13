# System Architecture & Business Flow

## 1. Core Business Flows
1. **Order & Stock Flow:**
   - รับ Order ใหม่ (`POST /orders`) → ตรวจสอบ `stock_qty` → ตัดสต็อกแบบ Atomic Transaction → บันทึก Order
   - หาก `stock_qty < min_threshold` → ยิง **Webhook** (`low_stock_alert`) ไปยัง **n8n** เพื่อแจ้งเตือนและสร้าง Draft PO
2. **AI Ops Copilot Flow (Agent Routing):**
   - ผู้ใช้ถามคำถาม → Agent วิเคราะห์ Intent:
     - **Policy / Procedure Question** (เช่น เงื่อนไขคืนสินค้า, ขั้นตอนรับของ) → เรียก `search_sop_rag` (Hybrid Search + Reranker + Citation)
     - **Live Operational Data** (เช่น สินค้า A เหลือกี่ชิ้น, สถานะออเดอร์ #102) → เรียก `get_product_stock` / `get_order_status` (REST API / SQL)

## 2. Sequence Diagram (Order + Low Stock Webhook)

```mermaid
sequenceDiagram
    participant Staff as Ops / Frontend
    participant API as FastAPI Backend
    participant DB as SQLite / Postgres
    participant N8N as n8n Webhook

    Staff->>API: POST /orders (product_id, qty)
    API->>DB: Check stock & deduct qty
    alt stock_qty < min_threshold
        API->>N8N: POST /webhook/low-stock (product, current_qty, supplier)
        N8N-->>Staff: Send Alert + Draft Purchase Order
    end
    API-->>Staff: 201 Created (Order Confirmed)
```
