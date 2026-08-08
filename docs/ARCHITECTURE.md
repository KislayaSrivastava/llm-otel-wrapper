# Architecture

## Design goal

Add observability to LLM calls without requiring every call site to be rewritten. Two mechanisms serve that, for two different situations:

1. **`instrument_bedrock_client()`** — for a known client shape (boto3's `bedrock-runtime`), wrap its methods in place. This is the "just works" path: instrument once, at client construction, and every call site downstream is traced automatically.
2. **`@trace_llm_call`** — for anything `instrument_bedrock_client()` doesn't know about (a different provider's SDK, a custom HTTP call). Explicit, but still keeps span-creation boilerplate out of the calling code.

## Why wrapping (composition) instead of monkey-patching the class or subclassing

`instrument_bedrock_client()` replaces `client.converse` on the *instance*, not on the `botocore` client class globally. That's a deliberate choice: it means instrumenting one client doesn't silently affect every other Bedrock client in the same process (e.g. a differently-configured client in a test, or one pointed at a different region). The tradeoff is that you have to remember to instrument each client you create — an explicit step, not implicit global behavior. For an observability library, explicit felt like the right default: surprising global side effects are exactly the kind of thing observability tooling should avoid causing.

## Span attribute design

Two tiers:
- **`gen_ai.*`** — OpenTelemetry's GenAI semantic conventions, used wherever they cover something (system, operation, model, token usage). This keeps traces interoperable with any backend that understands the convention (Datadog, Honeycomb, New Relic, and Jaeger all support it), rather than inventing a private schema.
- **`llm_otel.*`** — clearly namespaced custom attributes for what the spec doesn't cover yet, currently just `estimated_cost_usd`. Namespacing custom attributes separately from the spec's own namespace avoids the two colliding if the spec later adds its own cost attribute under `gen_ai.*`.

Latency is *not* stored as a custom attribute — a span's own start/end time already captures duration natively, and Jaeger (like any OTel backend) displays it without help. Adding a redundant `llm_otel.latency_ms` attribute would just be duplicating data the span already carries.

## Why `invoke_model` needs body-stream handling that `converse` doesn't

Bedrock's `invoke_model` API (used here for embedding calls) returns the response body as a single-read stream (`botocore.response.StreamingBody`). The wrapper has to read it once to extract what it needs, then hand the caller a fresh, re-readable stream (`io.BytesIO`) containing the same bytes — otherwise the second `.read()` (the caller's) would return empty. `converse` doesn't have this problem; its response is a plain dict.

## Testing strategy

Every test uses OTel's `InMemorySpanExporter` rather than a live Jaeger instance or real AWS credentials — spans are inspected directly as Python objects after each call. Getting this working required reaching past OpenTelemetry's public API in test setup (see `tests/conftest.py`): `set_tracer_provider()` is deliberately a set-once operation in production code, guarded by an internal `Once` object — not just the provider variable itself. Tests reset both to get a clean provider per test.

## What's deliberately out of scope for v0.1

- **Streaming responses** — `converse_stream`/`invoke_model_with_response_stream` aren't wrapped yet; token counts for streamed responses need different handling (accumulating across chunks) than for a single complete response.
- **Metrics** (cumulative cost/token counters, separate from per-call spans) — spans answer "what happened on this call"; metrics would answer "how much have I spent this hour," a genuinely different question worth its own design pass rather than bolting on.
