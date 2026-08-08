"""
Wrap a real Bedrock client, make a few calls, view the traces in Jaeger.

    1. docker compose up -d
    2. pip install -e ".[bedrock]"
    3. python examples/demo_bedrock_calls.py
    4. open http://localhost:16686, select service "llm-otel-wrapper",
       click "Find Traces"

Requires AWS credentials with bedrock:InvokeModel permission and a model
you have access to -- see the main project's README if you need to check
model/inference-profile access.
"""
import boto3

from llm_otel import configure_tracing, instrument_bedrock_client

MODEL_ID = "us.amazon.nova-lite-v1:0"

configure_tracing()  # exports to Jaeger at localhost:4317 by default

client = boto3.client("bedrock-runtime", region_name="us-east-1")
client = instrument_bedrock_client(client)

questions = [
    "Say hello in one word.",
    "Name one AWS compute service.",
    "What is 12 * 7?",
]

for question in questions:
    response = client.converse(
        modelId=MODEL_ID,
        messages=[{"role": "user", "content": [{"text": question}]}],
    )
    answer = response["output"]["message"]["content"][0]["text"]
    print(f"Q: {question}\nA: {answer}\n")

print("Done -- check http://localhost:16686 for the traces.")
