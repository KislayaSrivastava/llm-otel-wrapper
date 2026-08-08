from llm_otel.pricing import estimate_cost


def test_known_model_returns_cost():
    cost = estimate_cost("us.amazon.nova-lite-v1:0", input_tokens=1000, output_tokens=500)
    assert cost is not None
    assert cost > 0


def test_unknown_model_returns_none():
    assert estimate_cost("some-model-not-in-the-table", 1000, 500) is None


def test_zero_tokens_returns_zero_cost():
    assert estimate_cost("us.amazon.nova-lite-v1:0", 0, 0) == 0.0


def test_embedding_model_output_tokens_dont_add_cost():
    # Titan Embed has output rate 0.0 -- output tokens shouldn't matter
    cost_no_output = estimate_cost("amazon.titan-embed-text-v2:0", 1000, 0)
    cost_with_output = estimate_cost("amazon.titan-embed-text-v2:0", 1000, 500)
    assert cost_no_output == cost_with_output
