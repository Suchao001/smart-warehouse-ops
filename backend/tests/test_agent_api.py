"""API tests for Micro 3.3: Unified POST /ask endpoint."""

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.agent.router import OpsAgentRouter
from app.main import app
from app.rag.loader import load_sop_chunks
from app.rag.pipeline import MockLLMClient, RagPipeline
from app.rag.retriever import HybridRetriever


class FakeCopilotClient:
    """Deterministic tool-calling mock for testing POST /ask."""

    def complete(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        last = messages[-1]
        if last["role"] == "tool":
            return {"role": "assistant", "content": f"คำตอบ: {last['content']}"}

        question = last["content"]
        if "ออเดอร์" in question:
            call = ("get_order_status", {"order_id": 1})
        elif "SKU-" in question:
            call = ("get_product_stock", {"query": "SKU-002"})
        else:
            call = ("search_sop_rag", {"question": question})

        return {
            "role": "assistant",
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {
                        "name": call[0],
                        "arguments": json.dumps(call[1]),
                    },
                }
            ],
        }


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_copilot.db"
    monkeypatch.setenv("WAREHOUSE_DB_PATH", str(db_file))
    rag = RagPipeline(HybridRetriever(load_sop_chunks()), llm_client=MockLLMClient())
    app.state.rag_pipeline = rag
    app.state.agent_router = OpsAgentRouter(rag_pipeline=rag, llm_client=FakeCopilotClient())
    with TestClient(app) as test_client:
        yield test_client
    app.state.agent_router = None
    app.state.rag_pipeline = None


def test_post_ask_routes_stock_query(client: TestClient) -> None:
    res = client.post("/ask", json={"question": "SKU-002 เหลือกี่ชิ้น?"})
    assert res.status_code == 200
    body = res.json()
    assert body["tool_used"] == "get_product_stock"
    assert body["citations"] == []
    assert '"stock_qty": 8' in body["answer"]


def test_post_ask_routes_order_query(client: TestClient) -> None:
    created = client.post(
        "/orders",
        json={"customer_name": "Copilot Buyer", "product_id": 1, "qty": 2},
    )
    assert created.status_code == 201

    res = client.post("/ask", json={"question": "ออเดอร์ #1 สถานะอะไร?"})
    assert res.status_code == 200
    body = res.json()
    assert body["tool_used"] == "get_order_status"
    assert "Copilot Buyer" in body["answer"]


def test_post_ask_routes_sop_query(client: TestClient) -> None:
    res = client.post("/ask", json={"question": "สินค้า Clearance รหัส CLR- คืนได้ไหม?"})
    assert res.status_code == 200
    body = res.json()
    assert body["tool_used"] == "search_sop_rag"
    assert "order_fulfillment_and_returns.md" in body["citations"]
