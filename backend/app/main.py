"""FastAPI application for core warehouse inventory and order operations."""

import sqlite3
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI, HTTPException, Response, status
from fastapi.middleware.cors import CORSMiddleware

from app.agent.router import OpsAgentRouter
from app.db import get_connection, init_db, seed_db
from app.rag.loader import DEFAULT_SOP_DIR, load_sop_chunks
from app.rag.pipeline import RagPipeline
from app.rag.retriever import HybridRetriever
from app.schemas import (
    AgentAskRequest,
    AgentAskResponse,
    OrderCreate,
    OrderOut,
    ProductCreate,
    ProductOut,
    ProductUpdate,
    RagAskRequest,
    RagAskResponse,
    RestockRequest,
    SopDocOut,
    SupplierOut,
)
from app.webhook import LowStockAlertPayload, send_low_stock_webhook


def get_rag_pipeline() -> RagPipeline:
    """Build or return a cached RagPipeline instance."""
    if not hasattr(app.state, "rag_pipeline") or app.state.rag_pipeline is None:
        retriever = HybridRetriever(chunks=load_sop_chunks())
        app.state.rag_pipeline = RagPipeline(retriever=retriever)
    return app.state.rag_pipeline


def get_agent_router() -> OpsAgentRouter:
    """Build or return a cached OpsAgentRouter instance."""
    if not hasattr(app.state, "agent_router") or app.state.agent_router is None:
        app.state.agent_router = OpsAgentRouter(rag_pipeline=get_rag_pipeline())
    return app.state.agent_router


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

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _row_to_product(row: sqlite3.Row) -> ProductOut:
    return ProductOut(
        id=row["id"],
        sku=row["sku"],
        name=row["name"],
        stock_qty=row["stock_qty"],
        min_threshold=row["min_threshold"],
        unit_price=row["unit_price"],
        supplier_id=row["supplier_id"],
        is_low_stock=row["stock_qty"] < row["min_threshold"],
    )


@app.get("/suppliers", response_model=list[SupplierOut])
def list_suppliers() -> list[SupplierOut]:
    """Return all suppliers for product creation and procurement reference."""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT id, name, contact_email, lead_time_days FROM suppliers ORDER BY id"
        ).fetchall()
        return [
            SupplierOut(
                id=r["id"],
                name=r["name"],
                contact_email=r["contact_email"],
                lead_time_days=r["lead_time_days"],
            )
            for r in rows
        ]
    finally:
        conn.close()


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
        return [_row_to_product(row) for row in rows]
    finally:
        conn.close()


@app.post("/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate) -> ProductOut:
    """Create a new SKU in the warehouse inventory."""
    conn = get_connection()
    try:
        supplier = conn.execute(
            "SELECT id FROM suppliers WHERE id = ?",
            (payload.supplier_id,),
        ).fetchone()
        if supplier is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Supplier not found",
            )
        try:
            cursor = conn.execute(
                """
                INSERT INTO products (sku, name, stock_qty, min_threshold, unit_price, supplier_id)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.sku.strip().upper(),
                    payload.name.strip(),
                    payload.stock_qty,
                    payload.min_threshold,
                    payload.unit_price,
                    payload.supplier_id,
                ),
            )
            conn.commit()
        except sqlite3.IntegrityError as exc:
            conn.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="SKU already exists",
            ) from exc

        row = conn.execute(
            """
            SELECT id, sku, name, stock_qty, min_threshold, unit_price, supplier_id
            FROM products
            WHERE id = ?
            """,
            (cursor.lastrowid,),
        ).fetchone()
        return _row_to_product(row)
    finally:
        conn.close()


@app.patch("/products/{product_id}", response_model=ProductOut)
def update_product(product_id: int, payload: ProductUpdate) -> ProductOut:
    """Update product fields such as name, stock_qty, min_threshold, or unit_price."""
    conn = get_connection()
    try:
        existing = conn.execute(
            """
            SELECT id, sku, name, stock_qty, min_threshold, unit_price, supplier_id
            FROM products
            WHERE id = ?
            """,
            (product_id,),
        ).fetchone()
        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found",
            )

        new_name = payload.name.strip() if payload.name is not None else existing["name"]
        new_stock = payload.stock_qty if payload.stock_qty is not None else existing["stock_qty"]
        new_min = (
            payload.min_threshold
            if payload.min_threshold is not None
            else existing["min_threshold"]
        )
        new_price = (
            payload.unit_price if payload.unit_price is not None else existing["unit_price"]
        )

        conn.execute(
            """
            UPDATE products
            SET name = ?, stock_qty = ?, min_threshold = ?, unit_price = ?
            WHERE id = ?
            """,
            (new_name, new_stock, new_min, new_price, product_id),
        )
        conn.commit()

        updated = conn.execute(
            """
            SELECT id, sku, name, stock_qty, min_threshold, unit_price, supplier_id
            FROM products
            WHERE id = ?
            """,
            (product_id,),
        ).fetchone()
        return _row_to_product(updated)
    finally:
        conn.close()


@app.post("/products/{product_id}/restock", response_model=ProductOut)
def restock_product(product_id: int, payload: RestockRequest) -> ProductOut:
    """Atomically increment product stock when receiving incoming inventory."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "UPDATE products SET stock_qty = stock_qty + ? WHERE id = ?",
            (payload.qty, product_id),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found",
            )
        conn.commit()
        updated = conn.execute(
            """
            SELECT id, sku, name, stock_qty, min_threshold, unit_price, supplier_id
            FROM products
            WHERE id = ?
            """,
            (product_id,),
        ).fetchone()
        return _row_to_product(updated)
    finally:
        conn.close()


@app.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int) -> Response:
    """Delete a product if it has no associated orders."""
    conn = get_connection()
    try:
        existing = conn.execute(
            "SELECT id FROM products WHERE id = ?",
            (product_id,),
        ).fetchone()
        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found",
            )
        try:
            conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
            conn.commit()
        except sqlite3.IntegrityError as exc:
            conn.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot delete product with existing orders",
            ) from exc
        return Response(status_code=status.HTTP_204_NO_CONTENT)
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
def create_order(payload: OrderCreate, background_tasks: BackgroundTasks) -> OrderOut:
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
                   p.sku, p.name AS product_name, p.stock_qty, p.min_threshold,
                   s.contact_email AS supplier_email, s.lead_time_days
            FROM orders o
            JOIN products p ON p.id = o.product_id
            JOIN suppliers s ON s.id = p.supplier_id
            WHERE o.id = ?
            """,
            (order_cursor.lastrowid,),
        ).fetchone()

        low_stock_triggered = created["stock_qty"] < created["min_threshold"]
        if low_stock_triggered:
            alert = LowStockAlertPayload(
                sku=created["sku"],
                product_name=created["product_name"],
                current_qty=created["stock_qty"],
                min_threshold=created["min_threshold"],
                supplier_email=created["supplier_email"],
                lead_time_days=created["lead_time_days"],
            )
            background_tasks.add_task(send_low_stock_webhook, alert)

        return OrderOut(
            id=created["id"],
            customer_name=created["customer_name"],
            product_id=created["product_id"],
            qty=created["qty"],
            status=created["status"],
            created_at=str(created["created_at"]),
            low_stock_triggered=low_stock_triggered,
        )
    finally:
        conn.close()


@app.post("/rag/ask", response_model=RagAskResponse)
def ask_sop(payload: RagAskRequest) -> RagAskResponse:
    """Answer an SOP question using the configured RAG retrieval mode."""
    pipeline = get_rag_pipeline()
    result = pipeline.ask(question=payload.question, mode=payload.mode)
    return RagAskResponse(
        answer=result.answer,
        citations=result.citations,
        mode=result.mode,
        latency_ms=result.latency_ms,
    )


@app.post("/ask", response_model=AgentAskResponse)
def ask_copilot(payload: AgentAskRequest) -> AgentAskResponse:
    """Unified AI Ops Copilot endpoint routing between SOP RAG and live SQLite tools."""
    agent = get_agent_router()
    result = agent.ask(question=payload.question)
    return AgentAskResponse(
        answer=result.answer,
        tool_used=result.tool_used,
        citations=result.citations,
        latency_ms=result.latency_ms,
    )


def _extract_sop_title(content: str, fallback: str) -> str:
    for line in content.splitlines():
        if line.startswith("# "):
            return line.removeprefix("# ").strip()
    return fallback


@app.get("/sops", response_model=list[SopDocOut])
def list_sops() -> list[SopDocOut]:
    """List all SOP markdown documents available for reference."""
    docs: list[SopDocOut] = []
    for path in sorted(DEFAULT_SOP_DIR.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        docs.append(
            SopDocOut(
                filename=path.name,
                title=_extract_sop_title(content, path.name),
                content=content,
            )
        )
    return docs


@app.get("/sops/{filename}", response_model=SopDocOut)
def get_sop(filename: str) -> SopDocOut:
    """Fetch a single SOP markdown document by filename (path-traversal safe)."""
    if "/" in filename or "\\" in filename or ".." in filename or not filename.endswith(".md"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="SOP document not found",
        )
    target = (DEFAULT_SOP_DIR / filename).resolve()
    if target.parent != DEFAULT_SOP_DIR.resolve() or not target.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="SOP document not found",
        )
    content = target.read_text(encoding="utf-8")
    return SopDocOut(
        filename=target.name,
        title=_extract_sop_title(content, target.name),
        content=content,
    )
