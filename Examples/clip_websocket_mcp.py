"""Expose the running local CLIP WebSocket to MCP clients over HTTP."""

import asyncio
import json
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from websockets.asyncio.client import connect


CLIP_URL = "ws://127.0.0.1:7681/"
server = FastMCP("Proteus CLIP", host="127.0.0.1", port=7682,
                 stateless_http=True, json_response=True)
read_only = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)


async def request(message: str) -> dict[str, Any]:
    if len(message.encode("utf-8")) > 128 * 1024:
        raise ValueError("CLIP accepts messages up to 128 KiB")
    async with connect(CLIP_URL, open_timeout=5, proxy=None) as socket:
        await socket.send(message)
        return json.loads(await asyncio.wait_for(socket.recv(), timeout=90))


@server.tool(annotations=read_only)
async def evaluate_proteus(source: str, model: str | None = None) -> dict[str, Any]:
    """Evaluate one Proteus infon. Return the engine status, result and diagnostics.

    By default the world is empty. Pass a public model ID from list_models
    to load that model for this evaluation. Each call starts fresh.
    """
    if model is not None:
        if not model.strip() or "\n" in model or "\r" in model:
            raise ValueError("Pass one model ID from list_models")
        return await request(f":model {model}\n{source}")
    if source in {":info", ":models"} or source.startswith(":model "):
        raise ValueError("Use the corresponding MCP tool or the model argument")
    return await request(source)


@server.tool(annotations=read_only)
async def engine_info() -> dict[str, Any]:
    """Get the running Proteus and CLIP versions, build status and compile time."""
    return await request(":info")


@server.tool(annotations=read_only)
async def list_models() -> dict[str, Any]:
    """List public model IDs installed on the CLIP workstation."""
    return await request(":models")


if __name__ == "__main__":
    server.run(transport="streamable-http")
