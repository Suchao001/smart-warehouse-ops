"""Tests for Micro 3.2: AI Agent Tool Router (SOP RAG vs SQLite stock/order tools)."""

import json
from pathlib import Path
from typing import Any

import pytest

from app.agent.router import OpsAgentRouter, query_inventory
from app.db import get_connection, init_db, seed_db
from app.rag.loader import load_sop_chunks
from app.rag.pipeline import MockLLMClient, RagPipeline
from app.rag.retriever import HybridRetriever


class FakeToolClient:
    """Deterministic tool-calling LLM mock for offline unit tests."""

    def complete(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        last = messages[-1]
        if last["role"] == "tool":
            return {"role": "assistant", "content": f"สรุปจากระบบ: {last['content']}"}

        question = last["content"]
        if "SKU-" in question or "กี่ชิ้น" in question:
            return {
                "role": "assistant",
                "tool_calls": [
                    {
                        "id": "call_stock_1",
                        "type": "function",
                        "function": {
                            "name": "get_product_stock",
                            "arguments": json.dumps({"query": "SKU-002"}),
                        },
                    }
                ],
            }
        return {
            "role": "assistant",
            "tool_calls": [
                {
                    "id": "call_rag_1",
                    "type": "function",
                    "function": {
                        "name": "search_sop_rag",
                        "arguments": json.dumps({"question": question}),
                    },
                }
            ],
        }


@pytest.fixture()
def seeded_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_file = tmp_path / "test_agent.db"
    monkeypatch.setenv("WAREHOUSE_DB_PATH", str(db_file))
    conn = get_connection(db_file)
    try:
        init_db(conn)
        seed_db(conn)
    finally:
        conn.close()


def test_agent_routes_stock_question_to_sqlite(seeded_db: None) -> None:
    rag = RagPipeline(HybridRetriever(load_sop_chunks()), llm_client=MockLLMClient())
    agent = OpsAgentRouter(rag_pipeline=rag, llm_client=FakeToolClient())

    res = agent.ask("สินค้า SKU-002 เหลือกี่ชิ้น?")
    assert res.tool_used == "get_product_stock"
    assert '"stock_qty": 8' in res.answer
    assert res.citations == []


def test_agent_routes_policy_question_to_rag(seeded_db: None) -> None:
    rag = RagPipeline(HybridRetriever(load_sop_chunks()), llm_client=MockLLMClient())
    agent = OpsAgentRouter(rag_pipeline=rag, llm_client=FakeToolClient())

    res = agent.ask("สินค้า Clearance รหัส CLR- คืนได้ไหม?")
    assert res.tool_used == "search_sop_rag"
    assert "order_fulfillment_and_returns.md" in res.citations


def test_query_inventory_filters_low_stock_items(seeded_db: None) -> None:
    low = query_inventory(only_low_stock=True)
    skus = {item["sku"] for item in low["items"]}
    assert skus == {"SKU-002", "CLR-901"}
    all_items = query_inventory(only_low_stock=False)
    assert all_items["count"] == 5
