"""
Shared test fixtures. Uses OTel's InMemorySpanExporter so tests can inspect
emitted spans directly, without a running Jaeger instance.

Resetting the internal _TRACER_PROVIDER before each test is a deliberate
workaround: OpenTelemetry's public API only allows set_tracer_provider()
to take effect once per process (by design, for production code). Tests
need a fresh provider per test to keep spans isolated, so we reach past
the public API here -- fine for tests, not something application code
should do.
"""
import pytest
from opentelemetry import trace as otel_trace
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.util._once import Once

from llm_otel.tracer import configure_tracing


@pytest.fixture
def span_exporter():
    # set_tracer_provider() is guarded by a Once object, not just the
    # _TRACER_PROVIDER variable -- both need resetting for a fresh provider
    # to actually take effect on the next configure_tracing() call.
    otel_trace._TRACER_PROVIDER = None
    otel_trace._TRACER_PROVIDER_SET_ONCE = Once()

    exporter = InMemorySpanExporter()
    configure_tracing(exporter=exporter, use_simple_processor=True)
    yield exporter
    exporter.clear()
