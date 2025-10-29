# Multi-Agent Polling System

A modular multi-agent system demonstrating an "always-on" polling coordinator with task delegation, HTTP API, and proper OpenTelemetry instrumentation with Arthur AI integration.

## Features

- **HTTP API Server**: FastAPI-based server exposing the polling agent via REST endpoints
- **Polling Agent**: An "always-on" coordinator that polls for work and delegates to executor
- **Executing Agent**: Worker agent that processes tasks from the polling agent
- **Sleep Tool**: Allows the agent to wait between polling cycles
- **Client/Server Architecture**: Submit tasks via HTTP API, agent processes them asynchronously
- **Modular Architecture**: Separated agents, tools, instrumentation, and server modules
- **Arthur Observability**: Automatic tracing and monitoring via OpenInference and OpenTelemetry
- **Isolated Traces**: Each poll cycle creates a separate trace with meaningful input/output metadata

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Create a `.env` file from the example:
```bash
cp .env.example .env
```

3. Add your Anthropic API key to the `.env` file:
```
ANTHROPIC_API_KEY=your_api_key_here
```

4. (Optional) Configure Arthur observability by adding to your `.env` file:
```
ARTHUR_ENGINE_URL=https://engine.arthur.ai
ARTHUR_API_KEY=your_arthur_api_key
ARTHUR_TASK_ID=your_task_id
```

If Arthur configuration is present, the agent will automatically send traces to Arthur for monitoring and observability. If not configured, the agent will run normally without tracing.

## Project Structure

```
sleep-agent/
├── agents/                    # Agent implementations
│   ├── polling_agent.py      # Coordinator agent (polls & delegates)
│   └── executing_agent.py    # Task executor agent
├── tools/                     # Tool definitions and execution
│   ├── sleep_tool.py         # Sleep tool
│   ├── message_tools.py      # Message checking tool
│   └── delegation_tool.py    # Task delegation tool
├── server/                    # HTTP API server
│   └── api.py                # FastAPI application
├── instrumentation/           # OpenTelemetry & Arthur integration
│   ├── arthur_setup.py       # Arthur configuration
│   └── tracing.py            # Tracing utilities
└── examples/                  # Example scripts
    ├── run_server.py         # Start the API server
    ├── client.py             # Example client
    ├── run_polling_agent.py  # Standalone polling agent (legacy)
    └── run_executing_agent.py # Standalone executor (legacy)
```

## Usage

### Client/Server Architecture (Recommended)

**Start the server:**
```bash
PYTHONPATH=. python examples/run_server.py
```

This starts a FastAPI server on http://localhost:8000 with:
- `POST /messages` - Submit tasks for processing
- `GET /status` - Check agent status and queue size
- `GET /` - Health check
- `GET /docs` - Interactive API documentation

**Run the example client:**
```bash
# In a separate terminal
PYTHONPATH=. python examples/client.py
```

The client will:
1. Check server health
2. Submit multiple example tasks
3. Display responses

**Submit tasks programmatically:**
```python
import httpx

# Submit a task
response = httpx.post(
    "http://localhost:8000/messages",
    json={"message": "Calculate 42 + 15"}
)
print(response.json())
```

### How It Works

The system uses a client/server architecture with an always-on polling agent:

1. **Client** submits tasks via HTTP API → messages are queued in server buffer
2. **Polling Agent** continuously checks the buffer using `check_for_messages` tool
3. **If message found**: Uses `delegate_to_executor` tool to send to Executing Agent
4. **If no message**: Uses `sleep` tool to wait before checking again
5. **Executing Agent** processes the task and returns result
6. Each polling cycle creates a separate trace with meaningful metadata

**Trace Metadata:**
- **Idle cycles** (no messages): Input shows "Polling check - no messages found"
- **Active cycles** (processing): Input shows "Task: {message_content}", output shows result

This pattern is useful for:
- Background agents that monitor queues
- Event-driven systems
- Asynchronous task execution
- Multi-agent coordination
- HTTP-based agent interfaces

### Standalone Mode (Legacy)

**Polling Agent:**
```bash
# Run automated demo
PYTHONPATH=. python examples/run_polling_agent.py

# Run interactive mode
PYTHONPATH=. python examples/run_polling_agent.py interactive
```

**Executing Agent:**
```bash
PYTHONPATH=. python examples/run_executing_agent.py
```

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Polling Loop                         │
│  (Each iteration = separate trace)                      │
└─────────────────────────────────────────────────────────┘
                        │
                        ▼
        ┌───────────────────────────────┐
        │   1. Check for Messages       │
        │   Tool: check_for_messages    │
        └───────────┬───────────────────┘
                    │
            ┌───────┴────────┐
            │                │
       No Message       Message Found
            │                │
            ▼                ▼
    ┌───────────────┐  ┌──────────────────────┐
    │ 2a. Sleep     │  │ 2b. Delegate Task    │
    │ Tool: sleep   │  │ Tool: delegate_to... │
    └───────────────┘  └──────────┬───────────┘
                                  │
                                  ▼
                       ┌─────────────────────┐
                       │  Executing Agent    │
                       │  Processes Task     │
                       └─────────────────────┘
```

## Example Usage

### Running the Polling Agent

```python
from agents.polling_agent import PollingAgent
from instrumentation import setup_arthur_tracing, is_arthur_configured

# Set up tracing
tracer = None
if is_arthur_configured():
    tracer_provider = setup_arthur_tracing(service_name="polling-agent")
    tracer = tracer_provider.get_tracer(__name__)

# Create and run polling agent
agent = PollingAgent(tracer=tracer)
agent.run_polling_loop(poll_interval=3)

# In another thread/process:
agent.send_message("Calculate 15 + 27")
```

## Arthur Observability

This project includes automatic instrumentation for Arthur AI observability using OpenInference and OpenTelemetry.

### What Gets Traced

When Arthur is configured, all Anthropic API calls are automatically traced, including:
- LLM prompts and completions
- Tool use (function calling)
- Token usage and costs
- Latency metrics
- Model parameters

### Trace Architecture

#### Polling Agent (Multi-Agent Swarm)
- **One trace per polling iteration**
- Analogous to web server tracing where each request gets its own trace
- Each trace contains:
  - Parent CHAIN span for that iteration (e.g., `PollingAgent.poll_cycle_1`)
  - LLM spans for coordinator decisions
  - TOOL spans for `check_for_messages`, `sleep`, or `delegate_to_executor`
  - Nested CHAIN span when delegating to ExecutingAgent
  - Nested LLM spans from ExecutingAgent

This architecture allows you to:
- Track individual poll cycles separately
- Identify slow iterations or errors
- Analyze delegation patterns
- Monitor multi-agent interactions

### How It Works

The `instrumentation/` module:
1. Loads Arthur configuration from environment variables
2. Sets up an OTLP exporter pointing to Arthur's trace endpoint
3. Configures OpenTelemetry with Arthur resource attributes
4. Instruments the Anthropic SDK using OpenInference
5. Provides utilities for creating properly structured spans

The instrumentation is non-invasive - if Arthur configuration is missing, the agent runs normally without tracing.

### Viewing Traces in Arthur

Once configured, traces will appear in your Arthur dashboard under the specified task ID. You can:
- Monitor agent performance in real-time
- Analyze token usage and costs
- Debug failed or slow requests
- Track tool usage patterns

### Testing Configuration

You can test your Arthur configuration by running:

```bash
python arthur_instrumentation.py
```

This will validate that all required environment variables are set.

## License

MIT
