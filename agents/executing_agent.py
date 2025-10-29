"""
Executing agent that performs tasks delegated to it.
"""

from typing import Optional
from anthropic import Anthropic
from dotenv import load_dotenv
from instrumentation.tracing import create_chain_span, set_chain_output

load_dotenv()


class ExecutingAgent:
    """An agent that executes tasks it receives."""

    def __init__(self, api_key: Optional[str] = None, model: str = "claude-3-5-haiku-20241022", tracer=None):
        """
        Initialize the executing agent.

        Args:
            api_key: Optional Anthropic API key
            model: Model to use for execution
            tracer: Optional OpenTelemetry tracer for instrumentation
        """
        self.client = Anthropic(api_key=api_key)
        self.model = model
        self.tracer = tracer

    def execute(self, task: str) -> str:
        """
        Execute a task and return the result.

        Args:
            task: The task description to execute

        Returns:
            The result of executing the task
        """
        with create_chain_span(self.tracer, "ExecutingAgent.execute", task) as span:
            result = self._execute_impl(task)
            set_chain_output(span, result)
            return result

    def _execute_impl(self, task: str) -> str:
        """Internal implementation of task execution."""
        print(f"\n[EXECUTING AGENT] Received task: {task}")

        # Create a system prompt that instructs the agent to be a helpful executor
        system_prompt = """You are an executing agent in a multi-agent system.
Your job is to complete tasks that are delegated to you efficiently and accurately.
Provide clear, concise responses to complete the task."""

        # Call the Anthropic API to execute the task
        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=system_prompt,
            messages=[
                {
                    "role": "user",
                    "content": task
                }
            ]
        )

        # Extract the text response
        result = ""
        for block in response.content:
            if block.type == "text":
                result += block.text

        print(f"[EXECUTING AGENT] Completed task. Result: {result}")

        return result
