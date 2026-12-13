"""Tests for Micro 2.3: Stage-2 Reranker (v3) and retrieval evaluation on eval_set.json."""

import json
from pathlib import Path

from app.rag.loader import load_sop_chunks
from app.rag.retriever import HybridRetriever

EVAL_SET_PATH = Path(__file__).resolve().parents[2] / "data" / "eval" / "eval_set.json"


def test_v3_reranker_ranks_exact_code_and_number_first() -> None:
    retriever = HybridRetriever(chunks=load_sop_chunks())
    results = retriever.retrieve("ออเดอร์รหัส EXP- ต้องแพ็กเสร็จภายในเวลากี่นาที?", mode="v3", top_k=3)
    assert len(results) == 3
    assert results[0].rank == 1
    assert results[0].chunk.source_file == "order_fulfillment_and_returns.md"
    assert "EXP-" in results[0].chunk.content


def test_v3_retrieval_hit_rate_on_eval_set() -> None:
    retriever = HybridRetriever(chunks=load_sop_chunks())
    items = json.loads(EVAL_SET_PATH.read_text(encoding="utf-8"))
    positive_items = [item for item in items if item["expected_source"] is not None]

    hits_at_3 = 0
    for item in positive_items:
        results = retriever.retrieve(item["question"], mode="v3", top_k=3)
        sources = [r.chunk.source_file for r in results]
        if item["expected_source"] in sources:
            hits_at_3 += 1

    hit_rate = hits_at_3 / len(positive_items)
    assert hit_rate >= 0.85
