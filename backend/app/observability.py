"""OpenTelemetry OTLP tracing setup compatible with Arize Phoenix."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

_TRACER_CONFIGURED = False


def configure_tracing(service_name: str = "smart-warehouse-ops") -> None:
    """Configure OTLP span export when PHOENIX_COLLECTOR_ENDPOINT is set."""
    global _TRACER_CONFIGURED
    if _TRACER_CONFIGURED:
        return

    endpoint = os.getenv("PHOENIX_COLLECTOR_ENDPOINT", "").strip()
    if not endpoint:
        _TRACER_CONFIGURED = True
        return

    provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
    exporter = OTLPSpanExporter(endpoint=endpoint, timeout=2)
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    _TRACER_CONFIGURED = True


@contextmanager
def trace_span(name: str, attributes: dict[str, Any] | None = None) -> Iterator[Any]:
    """Start an OpenTelemetry span with optional primitive attributes."""
    configure_tracing()
    tracer = trace.get_tracer("smart-warehouse-ops")
    with tracer.start_as_current_span(name) as span:
        if attributes:
            for key, value in attributes.items():
                if isinstance(value, (str, bool, int, float)):
                    span.set_attribute(key, value)
        yield span
