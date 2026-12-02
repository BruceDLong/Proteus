"""Expose the running local CLIP WebSocket to MCP clients over HTTP."""

import asyncio
import base64
import hashlib
import json
import os
import re
import shutil
import stat
import uuid
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.types import (
    BlobResourceContents, CallToolResult, EmbeddedResource, TextContent, ToolAnnotations,
)
from pydantic import AnyUrl
from websockets.asyncio.client import connect


CLIP_URL = "ws://127.0.0.1:7681/"
CLIP_WORK_DIR = Path(os.environ.get("CLIP_WORK_DIR", Path(__file__).resolve().parents[1] / "LocalBuild"))
DEFAULT_RENDER_DIR = CLIP_WORK_DIR / "renders"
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
        raise ValueError("Pass one model ID from load_model or list_models")
    return f":model {model}\n{message}"


def model_path(name: str) -> Path:
    path = Path(name)
    if (path.is_absolute() or ".." in path.parts or path.as_posix() != name
            or any(ord(c) < 32 for c in name) or path.suffix != ".pr"):
        raise ValueError("Expected a relative .pr path within the public model directory")
    return path


def stage_model(stage: Path, source: bytes, base_model: str | None, source_path: str | None) -> None:
    """Pin the public documents and build the ordered list of model roots."""
    installed = CLIP_WORK_DIR / "assets" / "public"
    upload = model_path(source_path) if source_path is not None else Path(f"clip-upload-{uuid.uuid4().hex}.pr")
    layers = []
    if base_model is not None and base_model.startswith("loaded:"):
        snapshot_id = base_model.removeprefix("loaded:")
        if not re.fullmatch(r"[0-9a-f]{32}", snapshot_id):
            raise ValueError("Invalid loaded model ID")
        parent = stage.parent / snapshot_id
        if not (parent / "layers").is_file():
            raise ValueError("Unknown loaded model ID")
        installed = parent / "public"
        layers = (parent / "layers").read_text(encoding="utf-8").splitlines()
    elif base_model is not None:
        model_path(base_model)
        if base_model in {"KernelKB.pr", "PublicKB.pr"}:
            layers.append("kernel KernelKB.pr")
        if base_model != "KernelKB.pr":
            layers.append(f"world {base_model}")

    public = stage / "public"
    public.mkdir()
    root = installed.resolve()
    for file in installed.rglob("*.pr"):
        try:
            resolved = file.resolve(strict=True)
        except (FileNotFoundError, RuntimeError):  # Dangling links and symlink loops are not public models.
            continue
        if resolved.is_relative_to(root) and resolved.suffix == ".pr" and resolved.is_file():
            dest = public / file.relative_to(installed)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(resolved, dest)
    for layer in layers:
        filename = layer.split(" ", 1)[1]
        if not (public / filename).is_file():
            raise ValueError(f"Unavailable base model file: {filename}")
    dest = public / upload
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(source)
    if upload.as_posix() == "KernelKB.pr":
        if "kernel KernelKB.pr" not in layers:
            layers.insert(0, "kernel KernelKB.pr")
    elif f"world {upload}" not in layers:
        layers.append(f"world {upload}")
    (stage / "layers").write_text("\n".join(layers) + "\n", encoding="utf-8")


@server.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False,
                                         idempotentHint=False, openWorldHint=False))
async def load_model(source: str, base_model: str | None = None, source_path: str | None = None) -> dict[str, Any]:
    """Validate and save a private Proteus model. Pass its model_id to evaluate_proteus or render_proteus.

    Source is one complete Proteus document. Omit base_model for an empty starting world, or pass
    KernelKB.pr, another installed model, or a previous upload ID to inherit its definitions.
    Set source_path to a public-relative .pr path to edit that file inside the snapshot,
    including relative imports. Use source_path="KernelKB.pr" to test a replacement kernel.
    Uploading a revision returns a new ID. IDs and pinned imports survive service restarts.
    """
    store = CLIP_WORK_DIR / "model-snapshots"
    try:
        data = source.encode("utf-8")
        if not source.strip() or len(data) > 1024 * 1024:
            raise ValueError("Supply one nonempty model document of at most 1 MiB")
        store.mkdir(mode=0o700, exist_ok=True)
        model_id = uuid.uuid4().hex
        stage = store / f".stage-{model_id}"
        stage.mkdir(mode=0o700)
        try:
            stage_model(stage, data, base_model, source_path)
            checked = await request(f":check-model {model_id}")
            if checked["status"] != "complete":
                return {"status": checked["status"], "model_id": None, "diagnostics": checked["diagnostics"]}
            stage.rename(store / model_id)
        finally:
            if stage.exists():
                shutil.rmtree(stage)
        return {"status": "complete", "model_id": f"loaded:{model_id}", "diagnostics": []}
    except ValueError as error:
        return {"status": "model_error", "model_id": None, "diagnostics": [str(error)]}
    except OSError as error:
        return {"status": "error", "model_id": None, "diagnostics": [f"Could not load the model: {error.strerror or error}"]}


@server.tool(annotations=read_only)
async def evaluate_proteus(source: str, model: str | None = None) -> dict[str, Any]:
    """Evaluate one Proteus infon. Return the engine status, result and diagnostics.

    By default the world is empty. Pass a model ID from load_model or list_models.
    Each query starts fresh and leaves the selected model unchanged.
    """
    words = source.split(maxsplit=1)
    if words and words[0] in {":render", ":model", ":info", ":models", ":check-model"}:
        raise ValueError("Use the corresponding MCP tool or the model argument")
    return await request(with_model(source, model))


@server.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False,
                                         idempotentHint=True, openWorldHint=False))
async def render_proteus(reference: str, model: str | None = None) -> CallToolResult:
    """Render a Proteus reference or expression and return the PNG file as an attachment.

    Select a model ID from load_model or list_models to resolve a reference. Render errors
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
