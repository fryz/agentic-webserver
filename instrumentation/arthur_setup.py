#!/usr/bin/env python3
"""
Arthur OTEL instrumentation setup for Anthropic agents.

This module configures OpenTelemetry to send traces to Arthur
using OpenInference instrumentation for Anthropic.
"""

import os
from dotenv import load_dotenv
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.resources import Resource
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from openinference.instrumentation.anthropic import AnthropicInstrumentor

# Load environment variables
load_dotenv()


def setup_arthur_tracing(service_name: str = "sleep-agent") -> TracerProvider:
    """
    Set up OpenTelemetry tracing to send data to Arthur.

    Args:
        service_name: Name of the service being traced

    Returns:
        TracerProvider instance configured for Arthur

    Environment Variables Required:
        ARTHUR_ENGINE_URL: Base URL for Arthur engine (e.g., http://localhost:3030)
        ARTHUR_API_KEY: Your Arthur API key
        ARTHUR_TASK_ID: The Arthur task ID for this model/agent
    """
    # Retrieve Arthur configuration from environment
    arthur_engine_url = os.getenv("ARTHUR_ENGINE_URL")
    arthur_api_key = os.getenv("ARTHUR_API_KEY")
    arthur_task_id = os.getenv("ARTHUR_TASK_ID")

    if not arthur_engine_url:
        raise ValueError("ARTHUR_ENGINE_URL environment variable is required")
    if not arthur_api_key:
        raise ValueError("ARTHUR_API_KEY environment variable is required")
    if not arthur_task_id:
        raise ValueError("ARTHUR_TASK_ID environment variable is required")

    # Configure OTLP exporter to send to Arthur
    otlp_endpoint = f"{arthur_engine_url}/v1/traces"
    headers = {"Authorization": f"Bearer {arthur_api_key}"}

    print(f"[ARTHUR] Configuring OTEL exporter to: {otlp_endpoint}")
    print(f"[ARTHUR] Task ID: {arthur_task_id}")

    otlp_exporter = OTLPSpanExporter(
        endpoint=otlp_endpoint,
        headers=headers
    )

    # Create resource with Arthur task metadata
    resource = Resource.create({
        "arthur.task": arthur_task_id,
        "service.name": service_name
    })

    # Set up tracer provider
    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(SimpleSpanProcessor(otlp_exporter))

    # Instrument Anthropic SDK
    AnthropicInstrumentor().instrument(tracer_provider=tracer_provider)

    print("[ARTHUR] Anthropic instrumentation enabled")

    return tracer_provider


def is_arthur_configured() -> bool:
    """
    Check if Arthur environment variables are configured.

    Returns:
        True if all required Arthur env vars are set, False otherwise
    """
    return all([
        os.getenv("ARTHUR_ENGINE_URL"),
        os.getenv("ARTHUR_API_KEY"),
        os.getenv("ARTHUR_TASK_ID")
    ])


if __name__ == "__main__":
    # Test configuration
    load_dotenv()

    if is_arthur_configured():
        print("✅ Arthur configuration found in environment")
        print(f"   Engine URL: {os.getenv('ARTHUR_ENGINE_URL')}")
        print(f"   Task ID: {os.getenv('ARTHUR_TASK_ID')}")
        print(f"   API Key: {'*' * 20}{os.getenv('ARTHUR_API_KEY', '')[-4:]}")
    else:
        print("❌ Arthur configuration missing")
        print("   Required environment variables:")
        print("   - ARTHUR_ENGINE_URL")
        print("   - ARTHUR_API_KEY")
        print("   - ARTHUR_TASK_ID")
