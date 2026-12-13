"""Tests for Micro 2.2: BM25, Vector, and Hybrid RRF retriever."""

import pytest

from app.rag.loader import load_sop_chunks
from app.rag.retriever import HybridRetriever


@pytest.fixture(scope="module")
def retriever() -> HybridRetriever:
    chunks = load_sop_chunks()
    return HybridRetriever(chunks=chunks)


def test_hybrid_v2_finds_exact_code_queries(retriever: HybridRetriever) -> None:
    results = retriever.retrieve("สินค้า Clearance รหัส CLR- คืนได้ไหม?", mode="v2", top_k=3)
    assert len(results) == 3
    sources = [r.chunk.source_file for r in results]
    assert "order_fulfillment_and_returns.md" in sources


def test_hybrid_v2_finds_thai_numeric_rule(retriever: HybridRetriever) -> None:
    results = retriever.retrieve("ของขาดเกิน 5% ต้องย้ายไปโซนไหน?", mode="v2", top_k=3)
    assert results[0].chunk.source_file == "warehouse_receiving_sop.md"


def test_vector_v1_returns_top_k_ranked_results(retriever: HybridRetriever) -> None:
    results = retriever.retrieve("ใบสั่งซื้อเกิน 50,000 บาท ใครอนุมัติ?", mode="v1", top_k=3)
    assert len(results) == 3
    assert results[0].rank == 1
    assert results[0].score >= results[1].score >= results[2].score
    assert "low_stock_reorder_policy.md" in [r.chunk.source_file for r in results]


def test_invalid_mode_raises_value_error(retriever: HybridRetriever) -> None:
    with pytest.raises(ValueError, match="Unsupported retrieval mode"):
        retriever.retrieve("test", mode="v99")
