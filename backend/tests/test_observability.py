"""Tests for Micro 5: OpenTelemetry / Arize Phoenix trace spans."""

from app.observability import trace_span


def test_trace_span_executes_cleanly_without_collector() -> None:
    with trace_span(
        "test.span",
        {"rag.mode": "v3", "rag.top_k": 3, "ignored_none": None},
    ) as span:
        span.set_attribute("test.ok", True)
