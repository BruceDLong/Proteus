"""Expose the running local CLIP WebSocket to MCP clients over HTTP."""

import asyncio
import base64
import hashlib
import json
import os
import re
import stat
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.types import (
    BlobResourceContents, CallToolResult, EmbeddedResource, TextContent, ToolAnnotations,
)
from pydantic import AnyUrl
from websockets.asyncio.client import connect


CLIP_URL = "ws://127.0.0.1:7681/"
DEFAULT_RENDER_DIR = Path(__file__).resolve().parents[1] / "LocalBuild" / "renders"
RENDER_DIR = Path(os.environ.get("CLIP_RENDER_DIR", DEFAULT_RENDER_DIR)).resolve()
PNG = "image/png"
server = FastMCP("Proteus CLIP", host="127.0.0.1", port=7682,
                 stateless_http=True, json_response=True)
read_only = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)


async def request(message: str) -> dict[str, Any]:
    if len(message.encode("utf-8")) > 128 * 1024:
        raise ValueError("CLIP accepts messages up to 128 KiB")
    async with connect(CLIP_URL, open_timeout=5, proxy=None) as socket:
        await socket.send(message)
        return json.loads(await asyncio.wait_for(socket.recv(), timeout=90))


@server.resource("clip://renders/{digest}/{filename}", mime_type=PNG)
def read_render(digest: str, filename: str) -> bytes:
    """Read a saved CLIP image by its verified content hash."""
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("Invalid render identifier")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}\.png", filename):
        raise ValueError("Invalid render filename")
    path = RENDER_DIR / f"{digest}.png"
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("Expected a render file")
        png = stream.read()
    if not png.startswith(b"\x89PNG\r\n\x1a\n") or hashlib.sha256(png).hexdigest() != digest:
        raise ValueError("Saved PNG does not match its render identifier")
    return png


def with_model(message: str, model: str | None) -> str:
    if model is None:
        return message
    if not model.strip() or "\n" in model or "\r" in model:
        raise ValueError("Pass one model ID from list_models")
    return f":model {model}\n{message}"


@server.tool(annotations=read_only)
async def evaluate_proteus(source: str, model: str | None = None) -> dict[str, Any]:
    """Evaluate one Proteus infon. Return the engine status, result and diagnostics.

    By default the world is empty. Pass a public model ID from list_models
    to load that model for this evaluation. Each call starts fresh.
    """
    words = source.split(maxsplit=1)
    if words and words[0] in {":render", ":model", ":info", ":models"}:
        raise ValueError("Use the corresponding MCP tool or the model argument")
    return await request(with_model(source, model))


@server.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False,
                                         idempotentHint=True, openWorldHint=False))
async def render_proteus(reference: str, model: str | None = None) -> CallToolResult:
    """Render a Proteus reference or expression and return the PNG file as an attachment.

    Select a public model ID to resolve a reference in that model. Render errors
    return diagnostics.
    """
    if reference.split(maxsplit=1)[:1] == ["--packet"]:
        raise ValueError("Pass the Proteus reference directly to render_proteus")
    reply = await request(with_model(f":render\n{reference}", model))
    content = []
    if reply["status"] == "complete":
        info = reply["result"]
        path = Path(info["path"])
        name = re.fullmatch(r"[#%]?([A-Za-z][A-Za-z0-9_-]{0,63})(?:\([^()\n]*\))?", reference.strip())
        filename = (name[1] if name else "proteus-render") + ".png"
        try:
            if path.parent != RENDER_DIR or path.suffix != ".png" or info["mime_type"] != PNG:
                raise ValueError("Unexpected CLIP render location or type")
            png = await asyncio.to_thread(read_render, path.stem, filename)
            if len(png) != info["bytes"]:
                raise ValueError("Saved PNG size differs from the render result")
        except (OSError, ValueError) as error:
            reply = {"status": "error", "result": None, "diagnostics": [f"Cannot attach the PNG: {error}"]}
        else:
            uri = f"clip://renders/{path.stem}/{filename}"
            content.append(EmbeddedResource(type="resource", resource=BlobResourceContents(
                uri=AnyUrl(uri), mimeType=PNG, blob=base64.b64encode(png).decode("ascii"))))
            reply["result"] = {"filename": filename, "mime_type": PNG, "bytes": len(png),
                               "kind": info["kind"], "uri": uri}
    content.append(TextContent(type="text", text=json.dumps(reply)))
    return CallToolResult(content=content, structuredContent=reply, isError=reply["status"] != "complete")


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
