"""Message checking tool definition and execution."""

import json
import queue
from typing import Dict, Any


CHECK_MESSAGES_TOOL = {
    "name": "check_for_messages",
    "description": "Check if there are any new messages or instructions from the user.",
    "input_schema": {
        "type": "object",
        "properties": {}
    }
}


def execute_check_messages(tool_input: Dict[str, Any], message_queue: queue.Queue) -> str:
    """
    Execute the check_for_messages tool.

    Args:
        tool_input: Dictionary (empty for this tool)
        message_queue: Queue to check for messages

    Returns:
        JSON string with execution result
    """
    print("[TOOL] Checking for new messages...")
    try:
        # Non-blocking check for messages
        message = message_queue.get_nowait()
        return json.dumps({
            "has_message": True,
            "message": message
        })
    except queue.Empty:
        return json.dumps({
            "has_message": False,
            "message": None
        })
