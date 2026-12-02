"""Run with LocalBuild/clip-mcp-venv/bin/python -m unittest Tests.clip_mcp_render."""
import base64
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from Examples import clip_websocket_mcp as adapter
from Tests.clip_websocket import CLIP, serve


class ClipMcpRenderTest(unittest.IsolatedAsyncioTestCase):
    async def test_attachment_matches_clip_and_resource(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            models = work / "assets" / "public"
            models.mkdir(parents=True)
            (models / "shapes.pr").write_text("{#rig={cube:{color:{hue:0}}}}")
            async with serve(CLIP, work) as (_, url, _):
                with patch.object(adapter, "CLIP_URL", url), patch.object(adapter, "RENDER_DIR", work / "renders"):
                    result = await adapter.render_proteus("#rig", "shapes.pr")
                    self.assertFalse(result.isError, result.structuredContent)
                    attachment, summary = result.content
                    info = result.structuredContent["result"]
                    self.assertEqual(attachment.type, "resource")
                    self.assertEqual(attachment.resource.mimeType, "image/png")
                    png = base64.b64decode(attachment.resource.blob, validate=True)
                    digest = hashlib.sha256(png).hexdigest()
                    self.assertEqual(png, (work / "renders" / f"{digest}.png").read_bytes())
                    self.assertEqual(info["filename"], "rig.png")
                    self.assertEqual(info["bytes"], len(png))
                    self.assertEqual(info["kind"], "3d")
                    self.assertEqual(info["uri"], f"clip://renders/{digest}/rig.png")
                    self.assertEqual(str(attachment.resource.uri), info["uri"])
                    self.assertNotIn(str(work), summary.text)
                    self.assertNotIn("packet", summary.text)
                    resource, = await adapter.server.read_resource(info["uri"])
                    self.assertEqual(resource.content, png)
                    self.assertEqual(resource.mime_type, "image/png")

                    missing = await adapter.render_proteus("%missing", "shapes.pr")
                    self.assertTrue(missing.isError)
                    self.assertTrue(missing.structuredContent["diagnostics"])
                    self.assertEqual([block.type for block in missing.content], ["text"])

                    saved = work / "renders" / f"{digest}.png"
                    saved.write_bytes(png[:-1])
                    with self.assertRaises(ValueError):
                        adapter.read_render(digest, "rig.png")
                    with self.assertRaises(ValueError):
                        adapter.read_render("../shapes", "rig.png")
