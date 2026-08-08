"""Central configuration, loaded from environment variables."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_name: str = os.getenv("LLM_OTEL_SERVICE_NAME", "llm-otel-wrapper")
    # Jaeger's all-in-one image (see docker-compose.yml) accepts OTLP/gRPC on 4317.
    otlp_endpoint: str = os.getenv("LLM_OTEL_OTLP_ENDPOINT", "localhost:4317")


settings = Settings()
