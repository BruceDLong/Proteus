"""Expose the running local CLIP WebSocket to MCP clients over HTTP."""

import asyncio
import base64
import json
from typing import Any, Literal

from mcp.server.fastmcp import FastMCP
from mcp.types import CallToolResult, ImageContent, TextContent, ToolAnnotations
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


def crc32c_byte(value: int) -> int:
    for _ in range(8):
        value = (value >> 1) ^ (0x82F63B78 if value & 1 else 0)
    return value


CRC32C = tuple(map(crc32c_byte, range(256)))


def png_from_packet(encoded: str, size: int) -> bytes:
    packet = base64.b64decode(encoded, validate=True)
    header, _, body = packet.partition(b"\n")
    png = body[:size]
    checksum = 0xFFFFFFFF
    for byte in png:
        checksum = CRC32C[(checksum ^ byte) & 255] ^ (checksum >> 8)
    trailer = b"\n'''" + f"{checksum ^ 0xFFFFFFFF:08x}".encode("ascii")
    if (header != b"'''" + str(size).encode("ascii") or body[size:] != trailer
            or not png.startswith(b"\x89PNG\r\n\x1a\n")):
        raise ValueError("CLIP returned an invalid PNG packet")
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
async def render_proteus(reference: str, model: str | None = None,
                         output: Literal["image", "file", "packet"] = "image") -> CallToolResult:
    """Render a Proteus reference or expression and save a PNG on the workstation.

    Choose image for a visible PNG, file for its path and size, or packet for
    the base64-encoded length-specified binary Proteus string. Select a public
    model ID to resolve a reference in that model.
    """
    command = ":render" if output == "file" else ":render --packet"
    reply = await request(with_model(f"{command}\n{reference}", model))
    content = []
    if reply["status"] == "complete" and output == "image":
        info = reply["result"]
        png = png_from_packet(info.pop("packet_base64"), info["bytes"])
        content.append(ImageContent(type="image", mimeType="image/png",
                                    data=base64.b64encode(png).decode("ascii")))
    content.append(TextContent(type="text", text=json.dumps(reply)))
    return CallToolResult(content=content, structuredContent=reply,
                          isError=reply["status"] != "complete")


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
