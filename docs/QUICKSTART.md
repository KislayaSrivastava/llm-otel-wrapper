# Quickstart

## Prerequisites

- Python 3.10+
- Docker (for Jaeger) -- or point `LLM_OTEL_OTLP_ENDPOINT` at any other OTLP collector you already have running
- For the live demo specifically: AWS credentials with `bedrock:InvokeModel` permission, and access to a Bedrock model/inference-profile in your account

## 1. Clone and install

```bash
git clone https://github.com/KislayaSrivastava/llm-otel-wrapper.git
cd llm-otel-wrapper

python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

pip install -e ".[bedrock,dev]"
```

`[bedrock]` pulls in `boto3` (only needed if you're using `instrument_bedrock_client`, not for the generic `@trace_llm_call` decorator). `[dev]` adds `pytest`/`ruff`.

## 2. Start Jaeger

```bash
docker compose up -d
```

Check it's up: [http://localhost:16686](http://localhost:16686) should load the Jaeger UI (no traces yet -- that's expected).

## 3. Run the demo

```bash
python examples/demo_bedrock_calls.py
```

This wraps a real Bedrock client, asks it three short questions, and prints the answers. Behind the scenes, each call emits a span.

## 4. View traces

Back in the Jaeger UI:
1. Select **Service**: `llm-otel-wrapper`
2. Click **Find Traces**
3. Click into any trace -- you'll see the span name (e.g. `chat us.amazon.nova-lite-v1:0`), duration, and all the `gen_ai.*`/`llm_otel.*` attributes in the span details panel

## 5. Run the tests

```bash
pytest -v
```

No Jaeger, no AWS credentials needed -- tests use OTel's in-memory span exporter.

## Using it in your own project

```python
from llm_otel import configure_tracing, instrument_bedrock_client
import boto3

configure_tracing()  # call once, at startup

client = boto3.client("bedrock-runtime", region_name="us-east-1")
client = instrument_bedrock_client(client)

# every call from here on is traced automatically
response = client.converse(modelId="...", messages=[...])
```

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| No traces appear in Jaeger UI | Jaeger not running (`docker compose ps` to check), or `LLM_OTEL_OTLP_ENDPOINT` pointing somewhere else |
| `AccessDeniedException` in the demo | AWS credentials lack `bedrock:InvokeModel`, or you don't have access to the model/inference-profile in `examples/demo_bedrock_calls.py` -- swap `MODEL_ID` for one you've confirmed access to |
| Spans show up but `llm_otel.estimated_cost_usd` is missing | Model ID isn't in `src/llm_otel/pricing.py`'s table -- this is expected for models not yet added; the span itself is still complete, just without a cost estimate |
