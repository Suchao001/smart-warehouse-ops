"""Pydantic request and response schemas for the inventory and order API."""

from pydantic import BaseModel, Field


class ProductOut(BaseModel):
    """Inventory item representation returned by GET /products."""

    id: int
    sku: str
    name: str
    stock_qty: int
    min_threshold: int
    unit_price: float
    supplier_id: int
    is_low_stock: bool


class OrderCreate(BaseModel):
    """Payload for creating a new order via POST /orders."""

    customer_name: str = Field(..., min_length=1, max_length=200)
    product_id: int = Field(..., ge=1)
    qty: int = Field(..., ge=1)


class OrderOut(BaseModel):
    """Order representation returned by GET /orders/{order_id} and POST /orders."""

    id: int
    customer_name: str
    product_id: int
    qty: int
    status: str
    created_at: str
    low_stock_triggered: bool
