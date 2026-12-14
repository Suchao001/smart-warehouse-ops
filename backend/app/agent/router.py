"""AI Agent Tool Router choosing between Hybrid RAG (SOP) and SQLite operational tools."""

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from dotenv import load_dotenv

from app.db import get_connection
from app.observability import trace_span
from app.rag.pipeline import RagPipeline

load_dotenv()

AGENT_SYSTEM_PROMPT = """คุณคือ Smart Warehouse & Order Ops Copilot
คุณมีเครื่องมือ 4 ตัว:
1. search_sop_rag: ใช้เมื่อถามเรื่องกฎ นโยบาย ขั้นตอนการทำงาน (SOP) การรับของ เวลาตัดรอบ การคืน/เคลมสินค้า
2. list_inventory: ใช้เมื่อถามภาพรวมสินค้าในคลังทั้งหมด หรือถามว่า "มีสินค้าตัวไหนสต็อกต่ำ / ใกล้หมด (low stock) บ้าง"
3. get_product_stock: ใช้เมื่อถามเจาะจงสินค้า 1 ตัวด้วยรหัส SKU หรือชื่อสินค้า (เช่น SKU-001, SKU-002)
4. get_order_status: ใช้เมื่อถามสถานะหรือรายละเอียดของออเดอร์ตาม order_id

กติกา:
- เลือกเรียก Tool ที่ตรงกับคำถามก่อนตอบเสมอ ห้ามเดาตัวเลขสต็อกหรือกฎ SOP เอง
- ถ้าใช้ search_sop_rag ให้แนบชื่อไฟล์อ้างอิง [source_file] ในคำตอบด้วย"""

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search_sop_rag",
            "description": "Search warehouse SOP documents for policies, receiving rules, cut-off times, returns, and reorder rules.",
            "parameters": {
                "type": "object",
                "properties": {
                    "question": {"type": "string", "description": "SOP question in Thai or English"}
                },
                "required": ["question"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_inventory",
            "description": "List all products in the warehouse or filter only low-stock products where stock_qty < min_threshold.",
            "parameters": {
                "type": "object",
                "properties": {
                    "only_low_stock": {
                        "type": "boolean",
                        "description": "Set true when user asks which items are low stock / running low; false to list all inventory.",
                    }
                },
                "required": ["only_low_stock"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_product_stock",
            "description": "Look up a specific product's live stock quantity, min_threshold, and supplier info from SQLite by SKU or product name.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "SKU code (e.g. SKU-002) or product name keyword"}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_order_status",
            "description": "Look up live order status, customer name, and quantity from SQLite by numeric order_id.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "integer", "description": "Numeric order ID"}
                },
                "required": ["order_id"],
            },
        },
    },
]


class ToolChatClient(Protocol):
    """Protocol for chat completion clients supporting tool calling."""

    def complete(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Return the assistant message dict (may include 'tool_calls' or 'content')."""


class OpenRouterToolClient:
    """OpenRouter client with tool-calling support."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY", "")
        self.model = model or os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
        self.timeout_seconds = timeout_seconds

    def complete(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        if not self.api_key:
            raise RuntimeError("OPENROUTER_API_KEY is not set in environment or .env")

        payload: dict[str, Any] = {
            "model": self.model,
            "temperature": 0.0,
            "messages": messages,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        response = httpx.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]


@dataclass(frozen=True)
class AgentResponse:
    """Structured output returned by the AI Ops Agent."""

    answer: str
    tool_used: str | None
    citations: list[str]
    latency_ms: float


def query_inventory(only_low_stock: bool = False) -> dict[str, Any]:
    """List all products or only products where stock_qty < min_threshold."""
    conn = get_connection()
    try:
        where_clause = "WHERE p.stock_qty < p.min_threshold" if only_low_stock else ""
        rows = conn.execute(
            f"""
            SELECT p.id, p.sku, p.name, p.stock_qty, p.min_threshold, p.unit_price,
                   s.name AS supplier_name, s.lead_time_days
            FROM products p
            JOIN suppliers s ON s.id = p.supplier_id
            {where_clause}
            ORDER BY p.id
            """
        ).fetchall()
        return {
            "only_low_stock": only_low_stock,
            "count": len(rows),
            "items": [
                {
                    "sku": r["sku"],
                    "name": r["name"],
                    "stock_qty": r["stock_qty"],
                    "min_threshold": r["min_threshold"],
                    "is_low_stock": r["stock_qty"] < r["min_threshold"],
                    "unit_price": r["unit_price"],
                    "supplier_name": r["supplier_name"],
                    "lead_time_days": r["lead_time_days"],
                }
                for r in rows
            ],
        }
    finally:
        conn.close()


def query_product_stock(query: str) -> dict[str, Any]:
    """Fetch matching products from SQLite by SKU or name."""
    conn = get_connection()
    try:
        pattern = f"%{query.strip()}%"
        rows = conn.execute(
            """
            SELECT p.id, p.sku, p.name, p.stock_qty, p.min_threshold, p.unit_price,
                   s.name AS supplier_name, s.lead_time_days
            FROM products p
            JOIN suppliers s ON s.id = p.supplier_id
            WHERE UPPER(p.sku) LIKE UPPER(?) OR LOWER(p.name) LIKE LOWER(?)
            ORDER BY p.id
            LIMIT 5
            """,
            (pattern, pattern),
        ).fetchall()
        return {
            "matches": [
                {
                    "sku": r["sku"],
                    "name": r["name"],
                    "stock_qty": r["stock_qty"],
                    "min_threshold": r["min_threshold"],
                    "is_low_stock": r["stock_qty"] < r["min_threshold"],
                    "unit_price": r["unit_price"],
                    "supplier_name": r["supplier_name"],
                    "lead_time_days": r["lead_time_days"],
                }
                for r in rows
            ]
        }
    finally:
        conn.close()


def query_order_status(order_id: int) -> dict[str, Any]:
    """Fetch order details from SQLite by order_id."""
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT o.id, o.customer_name, o.qty, o.status, o.created_at,
                   p.sku, p.name AS product_name
            FROM orders o
            JOIN products p ON p.id = o.product_id
            WHERE o.id = ?
            """,
            (order_id,),
        ).fetchone()
        if row is None:
            return {"error": f"Order #{order_id} not found"}
        return {
            "order_id": row["id"],
            "customer_name": row["customer_name"],
            "sku": row["sku"],
            "product_name": row["product_name"],
            "qty": row["qty"],
            "status": row["status"],
            "created_at": str(row["created_at"]),
        }
    finally:
        conn.close()


class OpsAgentRouter:
    """Routes user questions to either Hybrid RAG or live SQLite operational tools."""

    def __init__(
        self,
        rag_pipeline: RagPipeline,
        llm_client: ToolChatClient | None = None,
    ) -> None:
        self.rag_pipeline = rag_pipeline
        self.llm_client = llm_client or OpenRouterToolClient()

    def _execute_tool(self, name: str, args: dict[str, Any]) -> tuple[str, list[str]]:
        if name == "search_sop_rag":
            rag_res = self.rag_pipeline.ask(args.get("question", ""), mode="v3")
            payload = {"answer": rag_res.answer, "citations": rag_res.citations}
            return json.dumps(payload, ensure_ascii=False), rag_res.citations
        if name == "list_inventory":
            only_low = bool(args.get("only_low_stock", False))
            return json.dumps(query_inventory(only_low_stock=only_low), ensure_ascii=False), []
        if name == "get_product_stock":
            return json.dumps(query_product_stock(args.get("query", "")), ensure_ascii=False), []
        if name == "get_order_status":
            return json.dumps(query_order_status(int(args["order_id"])), ensure_ascii=False), []
        return json.dumps({"error": f"Unknown tool: {name}"}), []

    def ask(self, question: str) -> AgentResponse:
        """Route a user question through tool-calling and synthesize the final reply."""
        with trace_span("agent.ask") as root_span:
            start = time.perf_counter()
            messages: list[dict[str, Any]] = [
                {"role": "system", "content": AGENT_SYSTEM_PROMPT},
                {"role": "user", "content": question},
            ]
            with trace_span("agent.route"):
                assistant_msg = self.llm_client.complete(messages, tools=TOOL_DEFINITIONS)
            tool_calls = assistant_msg.get("tool_calls") or []

            if not tool_calls:
                latency_ms = round((time.perf_counter() - start) * 1000, 2)
                root_span.set_attribute("agent.tool_used", "none")
                return AgentResponse(
                    answer=(assistant_msg.get("content") or "").strip(),
                    tool_used=None,
                    citations=[],
                    latency_ms=latency_ms,
                )

            messages.append(assistant_msg)
            first_call = tool_calls[0]
            tool_name = first_call["function"]["name"]
            tool_args = json.loads(first_call["function"].get("arguments") or "{}")
            root_span.set_attribute("agent.tool_used", tool_name)

            with trace_span("agent.tool", {"tool.name": tool_name}):
                tool_output, citations = self._execute_tool(tool_name, tool_args)

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": first_call["id"],
                    "content": tool_output,
                }
            )
            with trace_span("agent.synthesize", {"tool.name": tool_name}):
                final_msg = self.llm_client.complete(messages, tools=None)
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            root_span.set_attribute("agent.latency_ms", latency_ms)
            return AgentResponse(
                answer=(final_msg.get("content") or "").strip(),
                tool_used=tool_name,
                citations=citations,
                latency_ms=latency_ms,
            )
