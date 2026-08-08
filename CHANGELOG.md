# Changelog

## [Unreleased]

### Added
- README screenshot: real Jaeger trace showing all `gen_ai.*` attributes and `llm_otel.estimated_cost_usd` populated from an actual Bedrock call

### Fixed
- `docker-compose.yml`: Jaeger image tag `1.62` was never a published version; corrected to `1.76.0`

## [0.1.0] - 2026-08-08

### Added
- Core instrumentation: `instrument_bedrock_client()` (transparent client wrapping for `converse`/`invoke_model`) and `@trace_llm_call` (generic decorator for other providers)
- Spans built against OpenTelemetry's GenAI semantic conventions (`gen_ai.system`, `gen_ai.request.model`, `gen_ai.usage.input_tokens`/`output_tokens`), plus a custom `llm_otel.estimated_cost_usd` attribute
- Approximate Bedrock pricing table for cost estimation (Titan Embed, Nova Micro/Lite/Pro, Claude Haiku/Sonnet)
- docker-compose Jaeger setup, OTLP/gRPC export
- Runnable demo against a real Bedrock client
- Unit tests using OTel's InMemorySpanExporter (no live Jaeger or AWS credentials required)
- GitHub Actions CI (lint + test)
