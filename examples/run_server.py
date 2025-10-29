"""
Script to run the polling agent server.
"""

import uvicorn


def main():
    """Run the FastAPI server."""
    print("Starting Polling Agent Server...")
    print("=" * 50)
    print("Server will be available at: http://localhost:8000")
    print("API docs: http://localhost:8000/docs")
    print("Health check: http://localhost:8000/")
    print("\nPress Ctrl+C to stop the server")
    print("=" * 50)

    uvicorn.run(
        "server.api:app",
        host="0.0.0.0",
        port=8000,
        reload=False,  # Set to True for development
        log_level="info"
    )


if __name__ == "__main__":
    main()
