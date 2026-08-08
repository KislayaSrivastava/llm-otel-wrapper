"""
OpenTelemetry TracerProvider setup.

Kept separate from wrapper.py so tests can swap in an in-memory exporter
(see tests/conftest.py) without touching instrumentation logic, and so a
real application can call configure_tracing() once at startup with its own
exporter if OTLP-to-Jaeger isn't the right fit for its environment.
"""
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor

from .config import settings

_configured = False


def configure_tracing(exporter=None, use_simple_processor: bool = False):
    """Set up the global OTel TracerProvider. Call once at process start.

    Args:
        exporter: A SpanExporter instance. Defaults to an OTLP/gRPC exporter
            pointed at settings.otlp_endpoint (Jaeger). Tests pass an
            InMemorySpanExporter here instead.
        use_simple_processor: Use SimpleSpanProcessor (synchronous, exports
            each span immediately) instead of BatchSpanProcessor. Tests want
            this so spans are visible immediately after the call returns;
            production wants batching for lower overhead.
    """
    global _configured

    resource = Resource.create({"service.name": settings.service_name})
    provider = TracerProvider(resource=resource)

    if exporter is None:
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
            OTLPSpanExporter,
        )

        exporter = OTLPSpanExporter(endpoint=settings.otlp_endpoint, insecure=True)

    processor = SimpleSpanProcessor(exporter) if use_simple_processor else BatchSpanProcessor(exporter)
    provider.add_span_processor(processor)

    trace.set_tracer_provider(provider)
    _configured = True
    return provider


def get_tracer():
    if not _configured:
        configure_tracing()
    return trace.get_tracer("llm_otel")
