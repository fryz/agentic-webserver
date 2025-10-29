"""
FastAPI server for polling agent system.
"""

import threading
from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv

from agents.polling_agent import PollingAgent
from instrumentation import setup_arthur_tracing, is_arthur_configured

load_dotenv()

# Initialize tracing
tracer = None
if is_arthur_configured():
    tracer_provider = setup_arthur_tracing(service_name="polling-agent-server")
    tracer = tracer_provider.get_tracer(__name__)

# Initialize the polling agent
polling_agent = PollingAgent(tracer=tracer)

# FastAPI app
app = FastAPI(title="Polling Agent Server", version="1.0.0")

# Background thread for polling loop
polling_thread: Optional[threading.Thread] = None


class MessageRequest(BaseModel):
    """Request model for submitting a message."""
    message: str


class MessageResponse(BaseModel):
    """Response model for message submission."""
    status: str
    message: str


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str
    polling_active: bool


@app.on_event("startup")
async def startup_event():
    """Start the polling loop in a background thread."""
    global polling_thread

    def run_polling():
        polling_agent.run_polling_loop(poll_interval=3)

    polling_thread = threading.Thread(target=run_polling, daemon=True)
    polling_thread.start()
    print("[SERVER] Polling agent started in background thread")


@app.on_event("shutdown")
async def shutdown_event():
    """Stop the polling agent."""
    polling_agent.running = False
    print("[SERVER] Polling agent shutdown")


@app.get("/", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        polling_active=polling_agent.running
    )


@app.post("/messages", response_model=MessageResponse)
async def submit_message(request: MessageRequest):
    """
    Submit a message to the polling agent for processing.

    Args:
        request: Message request containing the message text

    Returns:
        Response indicating the message was queued successfully
    """
    if not request.message or not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    # Send message to the polling agent's queue
    polling_agent.send_message(request.message.strip())

    return MessageResponse(
        status="success",
        message=f"Message queued for processing: {request.message.strip()}"
    )


@app.get("/status")
async def get_status():
    """
    Get the current status of the polling agent.

    Returns:
        Status information including queue size and running state
    """
    return {
        "running": polling_agent.running,
        "queue_size": polling_agent.message_queue.qsize(),
        "model": polling_agent.model
    }
