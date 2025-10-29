"""Task delegation tool definition and execution."""

import json
from typing import Dict, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from agents.executing_agent import ExecutingAgent


DELEGATE_TO_EXECUTOR_TOOL = {
    "name": "delegate_to_executor",
    "description": "Delegate a task to the executing agent for processing. Use this when you receive a message that needs to be handled.",
    "input_schema": {
        "type": "object",
        "properties": {
            "task": {
                "type": "string",
                "description": "The task to delegate to the executing agent"
            }
        },
        "required": ["task"]
    }
}


def execute_delegate_to_executor(tool_input: Dict[str, Any], executing_agent: 'ExecutingAgent') -> str:
    """
    Execute the delegate_to_executor tool.

    Args:
        tool_input: Dictionary containing 'task'
        executing_agent: The executing agent to delegate to

    Returns:
        JSON string with execution result
    """
    task = tool_input["task"]
    print(f"[TOOL] Delegating task to executing agent: {task}")

    # Call the executing agent to process the task
    result = executing_agent.execute(task)

    return json.dumps({
        "status": "success",
        "result": result
    })
