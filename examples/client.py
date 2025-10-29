"""
Example client that sends messages to the polling agent server.
"""

import time
import httpx


def main():
    """Send example messages to the polling agent server."""
    base_url = "http://localhost:8000"

    print("Polling Agent Client")
    print("=" * 50)

    # Check server health
    print("\n1. Checking server health...")
    try:
        response = httpx.get(f"{base_url}/")
        print(f"   Status: {response.json()}")
    except httpx.ConnectError:
        print("   ERROR: Could not connect to server. Is it running?")
        print("   Start the server with: PYTHONPATH=. uvicorn server.api:app --reload")
        return

    # Get initial status
    print("\n2. Getting server status...")
    response = httpx.get(f"{base_url}/status")
    print(f"   {response.json()}")

    # Send multiple messages
    messages = [
        "Calculate the sum of 15 and 27",
        "What is 100 divided by 4?",
        "Tell me a fun fact about Python programming"
    ]

    print(f"\n3. Sending {len(messages)} messages...")
    for i, message in enumerate(messages, 1):
        print(f"\n   Message {i}: {message}")
        response = httpx.post(
            f"{base_url}/messages",
            json={"message": message}
        )
        result = response.json()
        print(f"   Response: {result['status']} - {result['message']}")
        time.sleep(0.5)  # Small delay between messages

    # Check final status
    print("\n4. Checking final status...")
    response = httpx.get(f"{base_url}/status")
    status = response.json()
    print(f"   Queue size: {status['queue_size']}")
    print(f"   Running: {status['running']}")

    print("\n" + "=" * 50)
    print("Messages sent successfully!")
    print("Check the server logs to see the polling agent processing them.")
    print("Traces will appear in Arthur if configured.")


if __name__ == "__main__":
    main()
