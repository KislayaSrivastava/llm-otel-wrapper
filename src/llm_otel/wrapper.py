"""
Instrumentation for LLM calls, emitting spans against OpenTelemetry's
GenAI semantic conventions (gen_ai.* attributes) where they exist, and
clearly-namespaced custom attributes (llm_otel.*) for the parts the spec
doesn't cover yet -- cost estimation, notably.

Note on spec maturity: as of mid-2026 the gen_ai.* conventions are still
in Development status (moved to their own dedicated spec repo in June
2026), not Stable. Attribute names here are built against the current
shape but may need updating if the spec changes before it stabilizes.

Two ways to use this:
  1. instrument_bedrock_client(client) -- wraps a boto3 bedrock-runtime
     client in place; every converse()/invoke_model() call after that is
     traced automatically, with no change to call sites.
  2. @trace_llm_call -- a generic decorator for any callable, for
     providers this doesn't wrap directly.
"""
import functools
import time

from opentelemetry.trace import Status, StatusCode

from .pricing import estimate_cost
from .tracer import get_tracer


def _record_success(span, model_id: str, operation: str, input_tokens: int, output_tokens: int):
    span.set_attribute("gen_ai.system", "aws.bedrock")
    span.set_attribute("gen_ai.operation.name", operation)
    span.set_attribute("gen_ai.request.model", model_id)
    span.set_attribute("gen_ai.usage.input_tokens", input_tokens)
    span.set_attribute("gen_ai.usage.output_tokens", output_tokens)

    cost = estimate_cost(model_id, input_tokens, output_tokens)
    if cost is not None:
        span.set_attribute("llm_otel.estimated_cost_usd", cost)
    span.set_status(Status(StatusCode.OK))


def _record_error(span, exc: Exception):
    span.set_attribute("error.type", type(exc).__name__)
    span.record_exception(exc)
    span.set_status(Status(StatusCode.ERROR, str(exc)))


def instrument_bedrock_client(client):
    """Wrap a boto3 bedrock-runtime client so converse() and invoke_model()
    calls automatically emit spans. Mutates and returns the same client.

    Safe to call more than once on different clients -- each gets its own
    wrapped methods, closing over that client's original methods.
    """
    tracer = get_tracer()

    if hasattr(client, "converse"):
        original_converse = client.converse

        @functools.wraps(original_converse)
        def traced_converse(*args, **kwargs):
            model_id = kwargs.get("modelId", "unknown")
            with tracer.start_as_current_span(f"chat {model_id}") as span:
                try:
                    response = original_converse(*args, **kwargs)
                except Exception as exc:
                    _record_error(span, exc)
                    raise
                usage = response.get("usage", {})
                _record_success(
                    span,
                    model_id,
                    "chat",
                    usage.get("inputTokens", 0),
                    usage.get("outputTokens", 0),
                )
                return response

        client.converse = traced_converse

    if hasattr(client, "invoke_model"):
        original_invoke_model = client.invoke_model

        @functools.wraps(original_invoke_model)
        def traced_invoke_model(*args, **kwargs):
            model_id = kwargs.get("modelId", "unknown")
            with tracer.start_as_current_span(f"embeddings {model_id}") as span:
                try:
                    response = original_invoke_model(*args, **kwargs)
                except Exception as exc:
                    _record_error(span, exc)
                    raise

                # invoke_model's body is a streaming payload that can only be
                # read once. Read it here, record what we need, then replace
                # it with a fresh stream so the caller can still read it too.
                raw_body = response["body"].read()
                token_count = kwargs.get("body", "")
                input_tokens = len(token_count) // 4 if isinstance(token_count, str) else 0

                _record_success(span, model_id, "embeddings", input_tokens, 0)

                import io

                response["body"] = io.BytesIO(raw_body)
                return response

        client.invoke_model = traced_invoke_model

    return client


def trace_llm_call(model_id_fn=None, operation: str = "chat"):
    """Generic decorator for tracing an arbitrary LLM-calling function, for
    providers not wrapped directly by instrument_bedrock_client.

    Args:
        model_id_fn: Optional callable(*args, **kwargs) -> str, extracting
            the model ID from the decorated function's own arguments. If
            omitted, gen_ai.request.model is left unset.
        operation: Value for gen_ai.operation.name (e.g. "chat", "embeddings").

    The decorated function's return value isn't inspected for token usage
    (unlike instrument_bedrock_client, which knows Bedrock's response shape)
    -- call span.set_attribute(...) yourself inside the function if you need
    token counts, via opentelemetry.trace.get_current_span().
    """

    def decorator(func):
        @functools.wraps(func)
        def wrapped(*args, **kwargs):
            tracer = get_tracer()
            model_id = model_id_fn(*args, **kwargs) if model_id_fn else "unknown"
            with tracer.start_as_current_span(f"{operation} {model_id}") as span:
                span.set_attribute("gen_ai.operation.name", operation)
                if model_id != "unknown":
                    span.set_attribute("gen_ai.request.model", model_id)
                start = time.perf_counter()
                try:
                    result = func(*args, **kwargs)
                except Exception as exc:
                    _record_error(span, exc)
                    raise
                span.set_attribute("llm_otel.duration_ms", (time.perf_counter() - start) * 1000)
                span.set_status(Status(StatusCode.OK))
                return result

        return wrapped

    return decorator
