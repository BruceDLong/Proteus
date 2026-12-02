"""Exercise model uploads against the compiled CLIP WebSocket worker."""
import base64
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from Examples import clip_websocket_mcp as clip
from Tests.clip_websocket import CLIP, serve


class ClipModelUploadTest(unittest.IsolatedAsyncioTestCase):
    async def upload(self, source, **options):
        result = await clip.load_model(source, **options)
        self.assertEqual(result["status"], "complete", result)
        return result["model_id"]

    async def expect_value(self, query, model, value):
        result = await clip.evaluate_proteus(query, model)
        self.assertEqual(result, {"status": "complete", "result": value, "diagnostics": []})

    async def test_reuse_inheritance_and_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            public = work / "assets" / "public"
            public.mkdir(parents=True)
            (public / "KernelKB.pr").write_text("{%INSERT values.pr\n}")
            values = public / "values.pr"
            values.write_text("{#factor=3}")
            with patch.object(clip, "CLIP_WORK_DIR", work), patch.object(clip, "RENDER_DIR", work / "renders"):
                async with serve(CLIP, work) as (_, url, _):
                    with patch.object(clip, "CLIP_URL", url):
                        first = await self.upload("{88 #peg={cube:{}} #amount=7}", base_model="KernelKB.pr")
                        values.write_text("{#factor=4}")
                        await self.expect_value("factor", first, "factor:3")
                        await self.expect_value("factor", "KernelKB.pr", "factor:4")
                        await self.expect_value("amount", first, "amount:7")
                        await self.expect_value("%W@[1]", first, "88")
                        image = await clip.render_proteus("#peg", first)
                        self.assertFalse(image.isError, image.structuredContent)
                        self.assertEqual(image.structuredContent["result"]["kind"], "3d")
                        self.assertTrue(base64.b64decode(image.content[0].resource.blob).startswith(b"\x89PNG"))
                        child = await self.upload("{99 #new-size=11}", base_model=first)
                        await self.expect_value("amount", child, "amount:7")
                        await self.expect_value("new-size", child, "new-size:11")
                        await self.expect_value("%W@[1]", child, "99")
                        await self.expect_value("%W@[1]", first, "88")
                        self.assertNotEqual((await clip.evaluate_proteus("new-size", first))["result"], "new-size:11")
                        local = await clip.evaluate_proteus("{#query-only=45 query-only}", first)
                        self.assertEqual(local["status"], "complete", local)
                        self.assertIn("query-only:45", local["result"])
                        self.assertNotEqual((await clip.evaluate_proteus("query-only", first))["result"], "query-only:45")
                        replacement = await self.upload("{#factor=12}", source_path="KernelKB.pr")
                        derived = await self.upload("{#pin={tube:{length:3 diameter:1 gauge:0.1}}}", base_model=replacement)
                        await self.expect_value("factor", derived, "factor:12")
                        await self.expect_value("factor", "KernelKB.pr", "factor:4")
                        edit = await self.upload("{#factor=5}", base_model=first, source_path="values.pr")
                        await self.expect_value("factor", edit, "factor:5")
                        await self.expect_value("%W@[1]", edit, "88")
                        await self.expect_value("factor", first, "factor:3")
                        self.assertEqual(values.read_text(), "{#factor=4}")
                        (public / "parts").mkdir()
                        (public / "parts" / "pin.pr").write_text("{#pin-size=6}")
                        nested = await self.upload("{%INSERT pin.pr\n}", source_path="parts/frame.pr")
                        await self.expect_value("pin-size", nested, "pin-size:6")
                        standalone = await self.upload("{#factor=99}")
                        await self.expect_value("factor", standalone, "factor:99")
                        self.assertEqual((await clip.list_models())["models"], ["KernelKB.pr", "parts/pin.pr", "values.pr"])
                async with serve(CLIP, work) as (_, url, _):
                    with patch.object(clip, "CLIP_URL", url):
                        await self.expect_value("factor", first, "factor:3")

    async def test_invalid_uploads_never_publish(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            public = work / "assets" / "public"
            public.mkdir(parents=True)
            (work / "private.pr").write_text("{#private-value=17}")
            (public / "outside.pr").symlink_to(work / "private.pr")
            (public / "trailing.pr").write_text("{42} {43}")
            async with serve(CLIP, work) as (_, url, _):
                with patch.object(clip, "CLIP_WORK_DIR", work), patch.object(clip, "CLIP_URL", url):
                    for source, base in [("", None), ("{", None), ("{1} {2}", None),
                                         ("{%INSERT outside.pr\n}", None), ("{%INSERT trailing.pr\n}", None),
                                         ("{}", "absent.pr"),
                                         ("{}", "../private.pr"), ("{}", "loaded:" + "0" * 32)]:
                        with self.subTest(source=source, base=base):
                            result = await clip.load_model(source, base)
                            self.assertIsNone(result["model_id"], result)
                            self.assertTrue(result["diagnostics"])
                    for path in ("../private.pr", "/absolute.pr", "ok.pr\nworld other.pr"):
                        self.assertIsNone((await clip.load_model("{}", source_path=path))["model_id"])
                    self.assertEqual(list((work / "model-snapshots").glob("*")), [])
                    unknown = await clip.evaluate_proteus("42", "loaded:" + "0" * 32)
                    self.assertTrue(unknown["diagnostics"])
                    self.assertIsNone(unknown["result"])
