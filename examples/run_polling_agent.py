#!/usr/bin/env python3
"""
Example: Running the polling agent with swarm architecture.
"""

import sys
import time
import threading
from agents.polling_agent import PollingAgent
from instrumentation import setup_arthur_tracing, is_arthur_configured


def demo_polling_agent():
    """Demonstrate the polling agent with timed message injection."""
    # Set up tracing if configured
    tracer = None
    if is_arthur_configured():
        try:
            tracer_provider = setup_arthur_tracing(service_name="polling-agent")
            tracer = tracer_provider.get_tracer(__name__)
            print("[INFO] Arthur tracing enabled")
        except Exception as e:
            print(f"[WARNING] Failed to set up Arthur tracing: {e}")
    else:
        print("[INFO] Arthur tracing not configured")

    agent = PollingAgent(tracer=tracer)

    # Start the agent in a separate thread
    agent_thread = threading.Thread(target=agent.run_polling_loop, args=(3,))
    agent_thread.daemon = True
    agent_thread.start()

    # Simulate messages coming in at different times
    time.sleep(8)
    agent.send_message("Please calculate 15 + 27")

    time.sleep(12)
    agent.send_message("What's the capital of France?")

    time.sleep(10)
    agent.send_message("Tell me a short joke")

    # Let it run for a bit more
    time.sleep(15)

    agent.running = False
    agent_thread.join(timeout=5)

    print("\n[DEMO] Completed!")


def interactive_polling_agent():
    """Run an interactive polling agent where you can send messages."""
    # Set up tracing if configured
    tracer = None
    if is_arthur_configured():
        try:
            tracer_provider = setup_arthur_tracing(service_name="polling-agent")
            tracer = tracer_provider.get_tracer(__name__)
            print("[INFO] Arthur tracing enabled")
        except Exception as e:
            print(f"[WARNING] Failed to set up Arthur tracing: {e}")
    else:
        print("[INFO] Arthur tracing not configured")

    agent = PollingAgent(tracer=tracer)

    print("\n" + "=" * 60)
    print("Interactive Polling Agent")
    print("=" * 60)
    print("The agent will poll every 3 seconds for new messages.")
    print("Type messages and press Enter to send them to the agent.")
    print("Type 'quit' to exit.")
    print("=" * 60 + "\n")

    # Start the agent in a separate thread
    agent_thread = threading.Thread(target=agent.run_polling_loop, args=(3,))
    agent_thread.daemon = True
    agent_thread.start()

    # Handle user input
    try:
        while agent.running:
            user_input = input()
            if user_input.lower() == 'quit':
                agent.running = False
                break
            if user_input.strip():
                agent.send_message(user_input)
    except KeyboardInterrupt:
        print("\n[SYSTEM] Stopping agent...")
        agent.running = False

    agent_thread.join(timeout=5)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "interactive":
        interactive_polling_agent()
    else:
        demo_polling_agent()
