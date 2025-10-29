"""
Tracing utilities for creating OpenInference-compliant spans.
"""

import json
from contextlib import contextmanager
from typing import Optional, Dict, Any
from opentelemetry import context, trace
from opentelemetry.trace import Status, StatusCode, Tracer
from openinference.semconv.trace import SpanAttributes


@contextmanager
def create_tool_span(
    tracer: Optional[Tracer],
    tool_name: str,
    tool_description: str,
    tool_input: Dict[str, Any]
):
    """
    Create a TOOL span with proper OpenInference attributes.

    Args:
        tracer: OpenTelemetry tracer (or None if tracing disabled)
        tool_name: Name of the tool
        tool_description: Description of the tool
        tool_input: Input parameters for the tool

    Yields:
        Context manager that handles span creation and cleanup
    """
    if not tracer:
        yield None
        return

    with tracer.start_as_current_span(f"Tool.{tool_name}") as span:
        span.set_attribute(SpanAttributes.OPENINFERENCE_SPAN_KIND, "TOOL")
        span.set_attribute(SpanAttributes.TOOL_NAME, tool_name)
        span.set_attribute(SpanAttributes.TOOL_DESCRIPTION, tool_description)
        span.set_attribute(SpanAttributes.INPUT_VALUE, json.dumps(tool_input))
        span.set_attribute(SpanAttributes.INPUT_MIME_TYPE, "application/json")

        try:
            yield span
            span.set_status(Status(StatusCode.OK))
        except Exception as e:
            span.set_status(Status(StatusCode.ERROR, str(e)))
            raise


def set_tool_output(span, output: str):
    """
    Set the output attributes on a tool span.

    Args:
        span: The span to update
        output: The output value (as string)
    """
    if span:
        span.set_attribute(SpanAttributes.OUTPUT_VALUE, output)
        span.set_attribute(SpanAttributes.OUTPUT_MIME_TYPE, "application/json")


@contextmanager
def create_chain_span(
    tracer: Optional[Tracer],
    name: str,
    input_value: str,
    input_mime_type: str = "text/plain"
):
    """
    Create a CHAIN span with proper OpenInference attributes.

    Args:
        tracer: OpenTelemetry tracer (or None if tracing disabled)
        name: Name of the chain/workflow
        input_value: Input to the chain
        input_mime_type: MIME type of the input

    Yields:
        Context manager that handles span creation and cleanup
    """
    if not tracer:
        yield None
        return

    with tracer.start_as_current_span(name) as span:
        span.set_attribute(SpanAttributes.OPENINFERENCE_SPAN_KIND, "CHAIN")
        span.set_attribute(SpanAttributes.INPUT_VALUE, input_value)
        span.set_attribute(SpanAttributes.INPUT_MIME_TYPE, input_mime_type)

        try:
            yield span
            span.set_status(Status(StatusCode.OK))
        except Exception as e:
            span.set_status(Status(StatusCode.ERROR, str(e)))
            raise


def set_chain_output(span, output: str, output_mime_type: str = "text/plain"):
    """
    Set the output attributes on a chain span.

    Args:
        span: The span to update
        output: The output value
        output_mime_type: MIME type of the output
    """
    if span:
        span.set_attribute(SpanAttributes.OUTPUT_VALUE, output)
        span.set_attribute(SpanAttributes.OUTPUT_MIME_TYPE, output_mime_type)


@contextmanager
def create_root_chain_span(
    tracer: Optional[Tracer],
    name: str,
    input_value: str,
    input_mime_type: str = "text/plain"
):
    """
    Create a root CHAIN span (not nested under any parent).

    This is useful for creating separate traces for each iteration
    of a long-running process (e.g., each poll cycle in a polling loop).

    Args:
        tracer: OpenTelemetry tracer (or None if tracing disabled)
        name: Name of the chain/workflow
        input_value: Input to the chain
        input_mime_type: MIME type of the input

    Yields:
        Context manager that handles span creation and cleanup
    """
    if not tracer:
        yield None
        return

    # Create a new context without a parent to make this a root span
    # This ensures each span starts a new trace
    detached_context = context.set_value("current_span", None)

    with tracer.start_as_current_span(name, context=detached_context) as span:
        span.set_attribute(SpanAttributes.OPENINFERENCE_SPAN_KIND, "CHAIN")
        span.set_attribute(SpanAttributes.INPUT_VALUE, input_value)
        span.set_attribute(SpanAttributes.INPUT_MIME_TYPE, input_mime_type)

        try:
            yield span
            span.set_status(Status(StatusCode.OK))
        except Exception as e:
            span.set_status(Status(StatusCode.ERROR, str(e)))
            raise
