# Database Schema & Data Flow

ออกแบบสำหรับ Phase 1 ด้วย SQLite (รองรับการย้ายไป PostgreSQL ได้ทันที)

## Entity-Relationship Diagram

```mermaid
erDiagram
    suppliers ||--o{ products : supplies
    products ||--o{ orders : ordered_in

    suppliers {
        int id PK
        text name
        text contact_email
        int lead_time_days
    }
    products {
        int id PK
        text sku UK
        text name
        int stock_qty
        int min_threshold
        real unit_price
        int supplier_id FK
    }
    orders {
        int id PK
        text customer_name
        int product_id FK
        int qty
        text status
        datetime created_at
    }
```

## Tables & Constraints

### 1. `suppliers`
| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | INTEGER | `PRIMARY KEY AUTOINCREMENT` | รหัส Supplier |
| `name` | TEXT | `NOT NULL` | ชื่อ Supplier |
| `contact_email` | TEXT | — | อีเมลสำหรับส่ง Draft PO |
| `lead_time_days` | INTEGER | `NOT NULL DEFAULT 7` | ระยะเวลาจัดส่ง (วัน) — ใช้คำนวณ Safety Stock ตาม `SOP-03` |

### 2. `products`
| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | INTEGER | `PRIMARY KEY AUTOINCREMENT` | รหัสสินค้า |
| `sku` | TEXT | `UNIQUE NOT NULL` | รหัส SKU เช่น `SKU-001` |
| `name` | TEXT | `NOT NULL` | ชื่อสินค้า |
| `stock_qty` | INTEGER | `NOT NULL CHECK (stock_qty >= 0)` | จำนวนคงเหลือปัจจุบัน (ห้ามติดลบ) |
| `min_threshold` | INTEGER | `NOT NULL DEFAULT 10` | เกณฑ์แจ้งเตือนสต็อกต่ำ |
| `unit_price` | REAL | `NOT NULL` | ราคาต่อหน่วย |
| `supplier_id` | INTEGER | `FOREIGN KEY -> suppliers(id)` | Supplier หลักของสินค้า |

### 3. `orders`
| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | INTEGER | `PRIMARY KEY AUTOINCREMENT` | รหัสออเดอร์ |
| `customer_name` | TEXT | `NOT NULL` | ชื่อลูกค้า |
| `product_id` | INTEGER | `FOREIGN KEY -> products(id)` | สินค้าที่สั่ง |
| `qty` | INTEGER | `NOT NULL CHECK (qty > 0)` | จำนวนที่สั่ง |
| `status` | TEXT | `NOT NULL DEFAULT 'CONFIRMED'` | `PENDING`, `CONFIRMED`, `SHIPPED`, `CANCELLED` |
| `created_at` | DATETIME | `DEFAULT CURRENT_TIMESTAMP` | เวลาที่สร้างออเดอร์ |
