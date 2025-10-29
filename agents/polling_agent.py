"""
Polling agent that coordinates task distribution.
"""

import queue
from typing import Optional, Dict, Any
from anthropic import Anthropic
from dotenv import load_dotenv
from agents.executing_agent import ExecutingAgent
from tools import (
    SLEEP_TOOL, CHECK_MESSAGES_TOOL, DELEGATE_TO_EXECUTOR_TOOL,
    execute_sleep, execute_check_messages, execute_delegate_to_executor
)
from instrumentation.tracing import create_tool_span, set_tool_output, create_root_chain_span

load_dotenv()


class PollingAgent:
    """An always-on agent that polls for work and delegates to executing agent."""

    def __init__(self, api_key: Optional[str] = None, model: str = "claude-3-5-haiku-20241022", tracer=None):
        """
        Initialize the polling agent.

        Args:
            api_key: Optional Anthropic API key
            model: Model to use
            tracer: Optional OpenTelemetry tracer for instrumentation
        """
        self.client = Anthropic(api_key=api_key)
        self.model = model
        self.tracer = tracer
        self.message_queue = queue.Queue()
        self.running = True

        # Create an executing agent for task delegation
        self.executing_agent = ExecutingAgent(api_key=api_key, model=model, tracer=tracer)

    def execute_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> str:
        """Execute a tool with proper instrumentation."""
        # Determine tool description
        tool_description = ""
        if tool_name == "sleep":
            tool_description = SLEEP_TOOL["description"]
        elif tool_name == "check_for_messages":
            tool_description = CHECK_MESSAGES_TOOL["description"]
        elif tool_name == "delegate_to_executor":
            tool_description = DELEGATE_TO_EXECUTOR_TOOL["description"]

        with create_tool_span(self.tracer, tool_name, tool_description, tool_input) as span:
            result = self._execute_tool_impl(tool_name, tool_input)
            set_tool_output(span, result)
            return result

    def _execute_tool_impl(self, tool_name: str, tool_input: Dict[str, Any]) -> str:
        """Internal tool execution."""
        if tool_name == "sleep":
            return execute_sleep(tool_input)
        elif tool_name == "check_for_messages":
            return execute_check_messages(tool_input, self.message_queue)
        elif tool_name == "delegate_to_executor":
            return execute_delegate_to_executor(tool_input, self.executing_agent)
        else:
            import json
            return json.dumps({"error": f"Unknown tool: {tool_name}"})

    def send_message(self, message: str):
        """Send a message to the agent (simulates external input)."""
        self.message_queue.put(message)
        print(f"\n[USER] New message queued: {message}\n")

    def run_polling_loop(self, poll_interval: int = 5):
        """
        Run the agent in an always-on polling mode.

        Each poll cycle (check for messages + action) creates a separate trace.

        Args:
            poll_interval: How many seconds to sleep between polls
        """
        try:
            self._run_polling_loop_impl(poll_interval)
        except KeyboardInterrupt:
            print("\n[SYSTEM] Stopping agent...")
            self.running = False

    def _run_polling_loop_impl(self, poll_interval: int):
        """Internal implementation of the polling loop."""
        system_prompt = f"""You are a polling coordinator in a multi-agent system.

Your job is to:
1. Check for new messages using the check_for_messages tool
2. If there's a message, use the delegate_to_executor tool to send it to the executing agent for processing
3. If there's no message, use the sleep tool to wait {poll_interval} seconds before checking again

IMPORTANT: Do NOT process messages yourself. Always delegate them to the executing agent using the delegate_to_executor tool.
Complete one full cycle (check + action) before finishing your response."""

        print(f"[AGENT] Starting polling loop (checking every {poll_interval}s)...")
        print("[AGENT] Send messages using agent.send_message(msg) or press Ctrl+C to stop\n")

        iteration = 0
        max_iterations = 100  # Safety limit

        while self.running and iteration < max_iterations:
            iteration += 1

            try:
                # Each iteration gets its own root span and fresh context
                with create_root_chain_span(
                    self.tracer,
                    f"PollingAgent.poll_cycle_{iteration}",
                    f"iteration={iteration}"
                ) as span:
                    # Fresh conversation context for this iteration
                    messages = [
                        {
                            "role": "user",
                            "content": f"Check for messages. If found, delegate to executor. If not, sleep for {poll_interval} seconds."
                        }
                    ]

                    # Keep processing until we complete one atomic operation
                    terminal_tool_executed = False
                    max_turns = 10  # Safety limit for this cycle

                    # Track what happened in this cycle for span metadata
                    message_content = None
                    action_result = None

                    for turn in range(max_turns):
                        response = self.client.messages.create(
                            model=self.model,
                            max_tokens=4096,
                            system=system_prompt,
                            messages=messages,
                            tools=[SLEEP_TOOL, CHECK_MESSAGES_TOOL, DELEGATE_TO_EXECUTOR_TOOL]
                        )

                        # Add assistant response to conversation
                        assistant_content = []
                        for block in response.content:
                            assistant_content.append(block)

                            if block.type == "text" and block.text.strip():
                                print(f"[AGENT] {block.text}")

                        messages.append({
                            "role": "assistant",
                            "content": assistant_content
                        })

                        # Handle tool use
                        if response.stop_reason == "tool_use":
                            tool_results = []

                            for block in response.content:
                                if block.type == "tool_use":
                                    result = self.execute_tool(block.name, block.input)
                                    tool_results.append({
                                        "type": "tool_result",
                                        "tool_use_id": block.id,
                                        "content": result
                                    })

                                    # Track message and action results for span metadata
                                    import json
                                    if block.name == "check_for_messages":
                                        result_data = json.loads(result)
                                        if result_data.get("has_message"):
                                            message_content = result_data.get("message")
                                    elif block.name == "delegate_to_executor":
                                        action_result = result
                                    elif block.name == "sleep":
                                        action_result = result

                                    # Check if this is a terminal tool (completes the cycle)
                                    if block.name in ["sleep", "delegate_to_executor"]:
                                        terminal_tool_executed = True

                            # Add tool results
                            messages.append({
                                "role": "user",
                                "content": tool_results
                            })

                            # If we executed a terminal tool, allow one more turn for LLM to respond, then exit
                            if terminal_tool_executed:
                                # Break after this - cycle is complete
                                break

                        elif response.stop_reason == "end_turn":
                            # Agent finished responding
                            # If we've already done a terminal tool, we're done
                            # Otherwise, this is premature - continue
                            if terminal_tool_executed:
                                break
                            # If no terminal tool yet, this shouldn't happen, but continue anyway

                    # Update span metadata based on what happened
                    from instrumentation.tracing import set_chain_output
                    if span and message_content:
                        # We processed a task
                        from openinference.semconv.trace import SpanAttributes
                        span.set_attribute(SpanAttributes.INPUT_VALUE, f"Task: {message_content}")
                        if action_result:
                            set_chain_output(span, action_result, "application/json")
                    elif span:
                        # Idle polling - no messages
                        from openinference.semconv.trace import SpanAttributes
                        span.set_attribute(SpanAttributes.INPUT_VALUE, "Polling check - no messages found")
                        if action_result:
                            set_chain_output(span, action_result, "application/json")

            except Exception as e:
                print(f"[ERROR] {e}")
                import time
                time.sleep(poll_interval)
