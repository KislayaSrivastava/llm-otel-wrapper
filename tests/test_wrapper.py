import io
import json
from unittest.mock import MagicMock

import pytest

from llm_otel.wrapper import instrument_bedrock_client, trace_llm_call


def test_converse_success_emits_span_with_expected_attributes(span_exporter):
    mock_client = MagicMock()
    mock_client.converse.return_value = {
        "output": {"message": {"content": [{"text": "hi"}]}},
        "usage": {"inputTokens": 10, "outputTokens": 5},
    }
    # Only give the mock a 'converse' attribute, not 'invoke_model', so
    # instrument_bedrock_client only wraps what's actually present.
    del mock_client.invoke_model

    client = instrument_bedrock_client(mock_client)
    response = client.converse(modelId="us.amazon.nova-lite-v1:0", messages=[])

    assert response["output"]["message"]["content"][0]["text"] == "hi"

    spans = span_exporter.get_finished_spans()
    assert len(spans) == 1
    span = spans[0]
    assert span.name == "chat us.amazon.nova-lite-v1:0"
    attrs = span.attributes
    assert attrs["gen_ai.system"] == "aws.bedrock"
    assert attrs["gen_ai.operation.name"] == "chat"
    assert attrs["gen_ai.request.model"] == "us.amazon.nova-lite-v1:0"
    assert attrs["gen_ai.usage.input_tokens"] == 10
    assert attrs["gen_ai.usage.output_tokens"] == 5
    assert "llm_otel.estimated_cost_usd" in attrs


def test_converse_error_records_exception_and_reraises(span_exporter):
    mock_client = MagicMock()
    mock_client.converse.side_effect = ValueError("boom")
    del mock_client.invoke_model

    client = instrument_bedrock_client(mock_client)

    with pytest.raises(ValueError, match="boom"):
        client.converse(modelId="us.amazon.nova-lite-v1:0", messages=[])

    spans = span_exporter.get_finished_spans()
    assert len(spans) == 1
    assert spans[0].attributes["error.type"] == "ValueError"
    assert spans[0].status.status_code.name == "ERROR"


def test_invoke_model_emits_embeddings_span_and_preserves_body(span_exporter):
    mock_client = MagicMock()
    fake_body = json.dumps({"embedding": [0.1, 0.2, 0.3]}).encode()
    mock_client.invoke_model.return_value = {"body": io.BytesIO(fake_body)}
    del mock_client.converse

    client = instrument_bedrock_client(mock_client)
    response = client.invoke_model(
        modelId="amazon.titan-embed-text-v2:0", body=json.dumps({"inputText": "test"})
    )

    # body should still be fully readable by the caller after instrumentation
    payload = json.loads(response["body"].read())
    assert payload["embedding"] == [0.1, 0.2, 0.3]

    spans = span_exporter.get_finished_spans()
    assert len(spans) == 1
    assert spans[0].name == "embeddings amazon.titan-embed-text-v2:0"
    assert spans[0].attributes["gen_ai.operation.name"] == "embeddings"


def test_trace_llm_call_decorator_with_model_id_fn(span_exporter):
    @trace_llm_call(model_id_fn=lambda model_id, prompt: model_id, operation="chat")
    def call_some_provider(model_id, prompt):
        return f"response to {prompt}"

    result = call_some_provider("gpt-4o-mini", "hello")

    assert result == "response to hello"
    spans = span_exporter.get_finished_spans()
    assert len(spans) == 1
    assert spans[0].attributes["gen_ai.request.model"] == "gpt-4o-mini"
    assert "llm_otel.duration_ms" in spans[0].attributes


def test_trace_llm_call_decorator_records_errors(span_exporter):
    @trace_llm_call(operation="chat")
    def failing_call():
        raise RuntimeError("provider timeout")

    with pytest.raises(RuntimeError):
        failing_call()

    spans = span_exporter.get_finished_spans()
    assert spans[0].attributes["error.type"] == "RuntimeError"
