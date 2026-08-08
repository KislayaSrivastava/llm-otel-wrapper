from llm_otel.tracer import get_tracer


def test_get_tracer_after_configure_produces_finished_spans(span_exporter):
    tracer = get_tracer()
    with tracer.start_as_current_span("manual-span") as span:
        span.set_attribute("test.attr", "value")

    spans = span_exporter.get_finished_spans()
    assert len(spans) == 1
    assert spans[0].name == "manual-span"
    assert spans[0].attributes["test.attr"] == "value"
