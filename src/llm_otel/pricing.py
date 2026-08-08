"""
Approximate Bedrock on-demand pricing for cost estimation in spans.

These figures are illustrative, not authoritative -- Bedrock pricing varies
by region, changes over time, and this table only covers a handful of
models. Verify against https://aws.amazon.com/bedrock/pricing/ before
relying on this for anything billing-critical. The point of estimating
cost in a trace isn't invoice-grade accuracy; it's making relative cost
visible per-call, right next to latency and token counts, so you can spot
an expensive model on a hot path before the bill shows up.

Rates are USD per 1,000,000 tokens, on-demand, us-east-1, as of Aug 2026.
"""

PRICING_PER_MILLION_TOKENS_USD = {
    "amazon.titan-embed-text-v2:0": {"input": 0.02, "output": 0.0},
    "amazon.nova-micro-v1:0": {"input": 0.035, "output": 0.14},
    "us.amazon.nova-micro-v1:0": {"input": 0.035, "output": 0.14},
    "amazon.nova-lite-v1:0": {"input": 0.06, "output": 0.24},
    "us.amazon.nova-lite-v1:0": {"input": 0.06, "output": 0.24},
    "amazon.nova-pro-v1:0": {"input": 0.80, "output": 3.20},
    "us.amazon.nova-pro-v1:0": {"input": 0.80, "output": 3.20},
    "anthropic.claude-haiku-4-5-20251001-v1:0": {"input": 0.80, "output": 4.00},
    "us.anthropic.claude-haiku-4-5-20251001-v1:0": {"input": 0.80, "output": 4.00},
    "anthropic.claude-sonnet-4-6": {"input": 3.00, "output": 15.00},
    "us.anthropic.claude-sonnet-4-6": {"input": 3.00, "output": 15.00},
}


def estimate_cost(model_id: str, input_tokens: int, output_tokens: int) -> float | None:
    """Return estimated USD cost for a call, or None if the model isn't in
    the table -- callers should treat None as "unknown," not zero."""
    rates = PRICING_PER_MILLION_TOKENS_USD.get(model_id)
    if rates is None:
        return None
    cost = (input_tokens * rates["input"] + output_tokens * rates["output"]) / 1_000_000
    return round(cost, 8)
