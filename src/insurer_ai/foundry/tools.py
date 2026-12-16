"""Adapters from the framework-neutral ToolSpec handlers to Agent Framework function tools."""

import asyncio
from typing import Any

from agent_framework import FunctionTool, tool

from insurer_ai.agents.models import ToolSpec
from insurer_ai.foundry.request_scope import current_scope


def to_function_tool(spec: ToolSpec) -> FunctionTool:
    """Wrap a ToolSpec so the caller identity comes from the verified request scope.

    The model supplies only the arguments declared in the schema; the user is never an argument.
    """

    async def _run(**arguments: Any) -> str:
        scope = current_scope()
        result = await asyncio.to_thread(spec.handler, arguments, scope.user)
        scope.chunks.update({c.chunk_id: c for c in result.chunks})
        scope.trace.append(f"tool:{spec.name}")
        return result.content

    return tool(
        _run,
        name=spec.name,
        description=spec.description,
        schema=spec.parameters,
        approval_mode="never_require",
    )
