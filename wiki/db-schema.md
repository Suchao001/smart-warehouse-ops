# Database Schema & Data Flow

ออกแบบสำหรับ Phase 1 ด้วย SQLite (รองรับการย้ายไป PostgreSQL ได้ทันที)

## Tables

### 1. `suppliers`
| Column | Type | Notes |
| --- | --- | --- |
| `id` | INTEGER PK | Auto increment |
| `name` | TEXT NOT NULL | ชื่อ Supplier |
| `contact_email` | TEXT | อีเมลสำหรับส่ง Draft PO |
| `lead_time_days` | INTEGER | ระยะเวลาจัดส่ง (วัน) |

### 2. `products`
| Column | Type | Notes |
| --- | --- | --- |
| `id` | INTEGER PK | Auto increment |
| `sku` | TEXT UNIQUE | รหัสสินค้า เช่น `SKU-001` |
| `name` | TEXT NOT NULL | ชื่อสินค้า |
| `stock_qty` | INTEGER NOT NULL | จำนวนคงเหลือปัจจุบัน |
| `min_threshold` | INTEGER NOT NULL | เกณฑ์แจ้งเตือนสต็อกต่ำ |
| `unit_price` | REAL NOT NULL | ราคาต่อหน่วย |
| `supplier_id` | INTEGER FK | อ้างอิง `suppliers.id` |

### 3. `orders`
| Column | Type | Notes |
| --- | --- | --- |
| `id` | INTEGER PK | Auto increment |
| `customer_name` | TEXT NOT NULL | ชื่อลูกค้า |
| `product_id` | INTEGER FK | อ้างอิง `products.id` |
| `qty` | INTEGER NOT NULL | จำนวนที่สั่ง |
| `status` | TEXT NOT NULL | `PENDING`, `CONFIRMED`, `SHIPPED`, `CANCELLED` |
| `created_at` | DATETIME | เวลาที่สร้างออเดอร์ |
