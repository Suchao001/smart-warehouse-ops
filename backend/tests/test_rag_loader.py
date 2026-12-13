"""Tests for Micro 2.1: Markdown-aware SOP loader and chunker."""

from app.rag.loader import load_sop_chunks, split_markdown_by_heading


def test_load_sop_chunks_from_mock_data() -> None:
    chunks = load_sop_chunks()
    # 3 SOP files, each has Overview + 2 sections = 9 chunks
    assert len(chunks) >= 6
    sources = {chunk.source_file for chunk in chunks}
    assert sources == {
        "warehouse_receiving_sop.md",
        "order_fulfillment_and_returns.md",
        "low_stock_reorder_policy.md",
    }


def test_chunks_keep_doc_title_and_section_intact() -> None:
    sample = "# SOP-99: Demo\n\nIntro line\n\n## 1. Rule A\nKeep 5% rule together."
    chunks = split_markdown_by_heading(sample, source_file="demo.md")
    assert len(chunks) == 2
    assert chunks[0].section == "Overview"
    assert chunks[1].section == "1. Rule A"
    assert "# SOP-99: Demo" in chunks[1].content
    assert "Keep 5% rule together." in chunks[1].content
