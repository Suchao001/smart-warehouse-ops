"""Tests for Micro 2.4: RAG generation pipeline and POST /rag/ask endpoint."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.rag.loader import load_sop_chunks
from app.rag.pipeline import MockLLMClient, RagPipeline
from app.rag.retriever import HybridRetriever


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_warehouse.db"
    monkeypatch.setenv("WAREHOUSE_DB_PATH", str(db_file))
    retriever = HybridRetriever(chunks=load_sop_chunks())
    app.state.rag_pipeline = RagPipeline(retriever=retriever, llm_client=MockLLMClient())
    with TestClient(app) as test_client:
        yield test_client
    app.state.rag_pipeline = None


def test_rag_ask_returns_grounded_answer_and_citations(client: TestClient) -> None:
    res = client.post(
        "/rag/ask",
        json={"question": "สินค้า Clearance รหัส CLR- คืนได้ไหม?", "mode": "v3"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["mode"] == "v3"
    assert "order_fulfillment_and_returns.md" in body["citations"]
    assert body["latency_ms"] >= 0


def test_rag_ask_out_of_scope_clears_citations(client: TestClient) -> None:
    res = client.post(
        "/rag/ask",
        json={"question": "นโยบายการเบิกค่าเดินทางเป็นอย่างไร?", "mode": "v3"},
    )
    assert res.status_code == 200
    body = res.json()
    assert "ไม่พบข้อมูลในเอกสาร SOP" in body["answer"]
    assert body["citations"] == []
