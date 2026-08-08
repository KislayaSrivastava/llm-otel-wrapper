# llm-otel-wrapper

![CI](https://github.com/KislayaSrivastava/llm-otel-wrapper/actions/workflows/ci.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)
![OpenTelemetry](https://img.shields.io/badge/OpenTelemetry-GenAI%20semconv-425CC7.svg)

Drop-in OpenTelemetry instrumentation for LLM API calls. Wrap a client once; every call after that emits a span with latency, token usage, and estimated cost — visible in Jaeger (or any OTLP-compatible backend), no changes to call sites.

```python
client = instrument_bedrock_client(boto3.client("bedrock-runtime"))

client.converse(modelId="us.amazon.nova-lite-v1:0", messages=[...])
# ^ automatically traced -- latency, tokens, and estimated cost, no other code changes
```

## Screenshot

A real trace from a real Bedrock call, captured in Jaeger — not staged:

![A Jaeger trace detail view showing a span named "chat us.amazon.nova-lite-v1:0" with tags including gen_ai.operation.name=chat, gen_ai.request.model=us.amazon.nova-lite-v1:0, gen_ai.system=aws.bedrock, gen_ai.usage.input_tokens=9, gen_ai.usage.output_tokens=55, llm_otel.estimated_cost_usd=0.00001374, and otel.status_code=OK](docs/screenshots/jaeger-trace-example.png)

Every `gen_ai.*` attribute populated from the real API response, plus the custom `llm_otel.estimated_cost_usd` — $0.00001374, which checks out by hand: 9 input tokens × $0.06/1M + 55 output tokens × $0.24/1M.

## Why this exists

Most LLM demos show the happy path — call the model, get an answer. Running one in production means answering different questions: which calls are slow, which are expensive, which model in a multi-model pipeline is the one actually costing money. This wraps that observability layer around any Bedrock client (or, via the generic decorator, any other provider) rather than requiring it be built into every call site by hand.

## What this demonstrates

- OpenTelemetry instrumentation, span design, and the emerging GenAI semantic conventions (`gen_ai.*`)
- Transparent wrapping (composition over modification) as an instrumentation pattern
- Cost-awareness baked into observability, not bolted on afterward
- Test design for OTel-instrumented code (in-memory span inspection, no live collector needed)

## Architecture

```mermaid
flowchart LR
    A[Your code] -->|client.converse| B[Wrapped method]
    B --> C[Original Bedrock call]
    C --> D[Response]
    B --> E[Span: gen_ai.* attributes<br/>+ estimated cost]
    E --> F[OTLP exporter]
    F --> G[Jaeger]
    B --> A
```

`instrument_bedrock_client()` replaces `client.converse`/`client.invoke_model` with wrapped versions that call straight through to the originals — same inputs, same outputs, same exceptions — while emitting a span around the call. Nothing about how you use the client changes.

## Span attributes

Built against [OpenTelemetry's GenAI semantic conventions](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/) — still in **Development status** as of mid-2026 (moved to its own dedicated spec repo in June 2026, not yet stable), used here because the shape is already solid and widely adopted by observability vendors.

| Attribute | Source | Example |
|---|---|---|
| `gen_ai.system` | fixed | `"aws.bedrock"` |
| `gen_ai.operation.name` | fixed | `"chat"` / `"embeddings"` |
| `gen_ai.request.model` | from call | `"us.amazon.nova-lite-v1:0"` |
| `gen_ai.usage.input_tokens` | from response | `142` |
| `gen_ai.usage.output_tokens` | from response | `38` |
| `llm_otel.estimated_cost_usd` | custom (not yet in spec) | `0.0000312` |
| `error.type` | on failure only | `"ValidationException"` |

## Quickstart

```bash
git clone https://github.com/KislayaSrivastava/llm-otel-wrapper.git
cd llm-otel-wrapper

python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -e ".[bedrock,dev]"

docker compose up -d          # starts Jaeger
python examples/demo_bedrock_calls.py
```

Then open [http://localhost:16686](http://localhost:16686), select service `llm-otel-wrapper`, and click "Find Traces." See [docs/QUICKSTART.md](docs/QUICKSTART.md) for the full walkthrough.

## Usage

**Wrap a client (recommended for Bedrock):**
```python
from llm_otel import configure_tracing, instrument_bedrock_client

configure_tracing()  # exports to Jaeger at localhost:4317 by default
client = instrument_bedrock_client(boto3.client("bedrock-runtime"))
```

**Decorate a function (for other providers):**
```python
from llm_otel import trace_llm_call

@trace_llm_call(model_id_fn=lambda model, prompt: model, operation="chat")
def call_openai(model, prompt):
    ...
```

## Running tests

```bash
pytest -v
```
Uses OTel's `InMemorySpanExporter` — no Jaeger, no AWS credentials, no network calls required.

## Roadmap

- [ ] Publish to PyPI
- [ ] Direct wrapping for OpenAI/Anthropic SDKs (beyond the generic decorator)
- [ ] OTel Metrics (cumulative cost/token counters), not just spans
- [ ] Streaming response support (`converse_stream`, `invoke_model_with_response_stream`)
- [ ] Pull live pricing from a config file/API instead of a hardcoded table

## License

MIT — see [LICENSE](LICENSE)
