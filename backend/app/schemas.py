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


class SupplierOut(BaseModel):
    """Supplier representation returned by GET /suppliers."""

    id: int
    name: str
    contact_email: str | None
    lead_time_days: int


class ProductCreate(BaseModel):
    """Payload for creating a new SKU via POST /products."""

    sku: str = Field(..., min_length=2, max_length=40)
    name: str = Field(..., min_length=1, max_length=200)
    stock_qty: int = Field(default=0, ge=0)
    min_threshold: int = Field(default=10, ge=0)
    unit_price: float = Field(..., ge=0)
    supplier_id: int = Field(..., ge=1)


class ProductUpdate(BaseModel):
    """Payload for updating product attributes via PATCH /products/{id}."""

    name: str | None = Field(default=None, min_length=1, max_length=200)
    stock_qty: int | None = Field(default=None, ge=0)
    min_threshold: int | None = Field(default=None, ge=0)
    unit_price: float | None = Field(default=None, ge=0)


class RestockRequest(BaseModel):
    """Payload for adding incoming stock via POST /products/{id}/restock."""

    qty: int = Field(..., ge=1)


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


class RagAskRequest(BaseModel):
    """Payload for asking a question against warehouse SOP documents."""

    question: str = Field(..., min_length=1, max_length=1000)
    mode: str = Field(default="v3", pattern="^(v1|v2|v3)$")


class RagAskResponse(BaseModel):
    """Grounded answer with source citations and measured latency."""

    answer: str
    citations: list[str]
    mode: str
    latency_ms: float


class AgentAskRequest(BaseModel):
    """Payload for the unified AI Ops Copilot endpoint (POST /ask)."""

    question: str = Field(..., min_length=1, max_length=1000)


class AgentAskResponse(BaseModel):
    """Unified Ops Copilot response including which tool was selected."""

    answer: str
    tool_used: str | None
    citations: list[str]
    latency_ms: float


class SopDocOut(BaseModel):
    """SOP markdown document returned for in-app citation viewing."""

    filename: str
    title: str
    content: str
