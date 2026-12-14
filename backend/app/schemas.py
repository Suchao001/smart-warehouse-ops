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
