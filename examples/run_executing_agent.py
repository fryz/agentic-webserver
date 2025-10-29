#!/usr/bin/env python3
"""
Example: Running the executing agent standalone.
"""

from agents.executing_agent import ExecutingAgent
from instrumentation import setup_arthur_tracing, is_arthur_configured


def main():
    """Example usage of the ExecutingAgent."""
    # Set up tracing if configured
    tracer = None
    if is_arthur_configured():
        try:
            tracer_provider = setup_arthur_tracing(service_name="executing-agent")
            tracer = tracer_provider.get_tracer(__name__)
            print("[INFO] Arthur tracing enabled")
        except Exception as e:
            print(f"[WARNING] Failed to set up Arthur tracing: {e}")
    else:
        print("[INFO] Arthur tracing not configured")

    # Create an executing agent
    agent = ExecutingAgent(tracer=tracer)

    print("=" * 60)
    print("ExecutingAgent Test")
    print("=" * 60)

    # Test task execution
    result1 = agent.execute("Calculate 15 + 27")
    print(f"\nResult: {result1}\n")

    result2 = agent.execute("What is the capital of France?")
    print(f"\nResult: {result2}\n")

    result3 = agent.execute("Tell me a short joke")
    print(f"\nResult: {result3}\n")


if __name__ == "__main__":
    main()
