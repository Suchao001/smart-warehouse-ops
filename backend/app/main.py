"""FastAPI application for core warehouse inventory and order operations."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status

from app.db import get_connection, init_db, seed_db
from app.schemas import OrderCreate, OrderOut, ProductOut


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Ensure database schema and seed data exist on startup."""
    conn = get_connection()
    try:
        init_db(conn)
        seed_db(conn)
    finally:
        conn.close()
    yield


app = FastAPI(
    title="Smart Warehouse & Order Ops API",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/products", response_model=list[ProductOut])
def list_products() -> list[ProductOut]:
    """Return all products with current stock and low-stock status."""
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, sku, name, stock_qty, min_threshold, unit_price, supplier_id
            FROM products
            ORDER BY id
            """
        ).fetchall()
        return [
            ProductOut(
                id=row["id"],
                sku=row["sku"],
                name=row["name"],
                stock_qty=row["stock_qty"],
                min_threshold=row["min_threshold"],
                unit_price=row["unit_price"],
                supplier_id=row["supplier_id"],
                is_low_stock=row["stock_qty"] < row["min_threshold"],
            )
            for row in rows
        ]
    finally:
        conn.close()


@app.get("/orders/{order_id}", response_model=OrderOut)
def get_order(order_id: int) -> OrderOut:
    """Fetch a single order by ID along with current product low-stock state."""
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT o.id, o.customer_name, o.product_id, o.qty, o.status, o.created_at,
                   p.stock_qty, p.min_threshold
            FROM orders o
            JOIN products p ON p.id = o.product_id
            WHERE o.id = ?
            """,
            (order_id,),
        ).fetchone()
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Order not found",
            )
        return OrderOut(
            id=row["id"],
            customer_name=row["customer_name"],
            product_id=row["product_id"],
            qty=row["qty"],
            status=row["status"],
            created_at=str(row["created_at"]),
            low_stock_triggered=row["stock_qty"] < row["min_threshold"],
        )
    finally:
        conn.close()


@app.post("/orders", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def create_order(payload: OrderCreate) -> OrderOut:
    """Create an order and atomically deduct stock to prevent overselling."""
    conn = get_connection()
    try:
        product = conn.execute(
            "SELECT id FROM products WHERE id = ?",
            (payload.product_id,),
        ).fetchone()
        if product is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found",
            )

        cursor = conn.execute(
            """
            UPDATE products
            SET stock_qty = stock_qty - ?
            WHERE id = ? AND stock_qty >= ?
            """,
            (payload.qty, payload.product_id, payload.qty),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Insufficient stock",
            )

        order_cursor = conn.execute(
            """
            INSERT INTO orders (customer_name, product_id, qty, status)
            VALUES (?, ?, ?, 'CONFIRMED')
            """,
            (payload.customer_name, payload.product_id, payload.qty),
        )
        conn.commit()

        created = conn.execute(
            """
            SELECT o.id, o.customer_name, o.product_id, o.qty, o.status, o.created_at,
                   p.stock_qty, p.min_threshold
            FROM orders o
            JOIN products p ON p.id = o.product_id
            WHERE o.id = ?
            """,
            (order_cursor.lastrowid,),
        ).fetchone()

        return OrderOut(
            id=created["id"],
            customer_name=created["customer_name"],
            product_id=created["product_id"],
            qty=created["qty"],
            status=created["status"],
            created_at=str(created["created_at"]),
            low_stock_triggered=created["stock_qty"] < created["min_threshold"],
        )
    finally:
        conn.close()
