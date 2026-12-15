"""Shared tool dispatch, used by the local loop and the Foundry runner alike."""

import json
from collections.abc import Mapping

from insurer_ai.agents.models import ToolResult, ToolSpec
from insurer_ai.identity import UserContext


def execute_tool(
    tools: Mapping[str, ToolSpec], name: str, raw_arguments: str, user: UserContext
) -> ToolResult:
    spec = tools.get(name)
    if spec is None:
        return ToolResult(json.dumps({"error": f"unknown tool {name}"}))
    try:
        arguments = json.loads(raw_arguments or "{}")
    except json.JSONDecodeError:
        return ToolResult(json.dumps({"error": "arguments must be valid JSON"}))
    if not isinstance(arguments, dict):
        return ToolResult(json.dumps({"error": "arguments must be a JSON object"}))
    # The caller identity comes from the runtime, never from model-supplied arguments,
    # so a prompt-injected model cannot widen its own access.
    return spec.handler(arguments, user)
