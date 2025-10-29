"""Sleep tool definition and execution."""

import time
import json
from typing import Dict, Any


SLEEP_TOOL = {
    "name": "sleep",
    "description": "Sleep for a specified number of seconds. Use this tool to wait before checking for new instructions.",
    "input_schema": {
        "type": "object",
        "properties": {
            "seconds": {
                "type": "number",
                "description": "Number of seconds to sleep"
            },
            "reason": {
                "type": "string",
                "description": "Optional reason for sleeping (e.g., 'waiting for user input', 'polling for updates')"
            }
        },
        "required": ["seconds"]
    }
}


def execute_sleep(tool_input: Dict[str, Any]) -> str:
    """
    Execute the sleep tool.

    Args:
        tool_input: Dictionary containing 'seconds' and optional 'reason'

    Returns:
        JSON string with execution result
    """
    seconds = tool_input["seconds"]
    reason = tool_input.get("reason", "No reason specified")

    print(f"[TOOL] Sleeping for {seconds} seconds (reason: {reason})")
    time.sleep(seconds)

    return json.dumps({
        "status": "success",
        "slept_seconds": seconds,
        "message": f"Slept for {seconds} seconds"
    })
