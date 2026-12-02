"""Run against the built CLIP binary using the Python websockets client."""
import asyncio
import base64
import json
import os
import pty
import re
import shutil
import signal
import socket
import subprocess
import tempfile
import unittest
from contextlib import asynccontextmanager
from pathlib import Path

from websockets.legacy.client import connect
from websockets.exceptions import ConnectionClosed, InvalidHandshake


ROOT = Path(__file__).resolve().parents[1]
CLIP = ROOT / "LocalBuild" / "clip"


@asynccontextmanager
async def serve(binary, work):
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    url = f"ws://127.0.0.1:{port}/"
    with (work / "server.log").open("w") as log:
        proc = subprocess.Popen([binary, "--mode", "websocket", "--port", str(port)],
                                cwd=work, stdout=log, stderr=log)
        try:
            for _ in range(100):
                try:
                    ws = await connect(url, open_timeout=1)
                    break
                except OSError:
                    if proc.poll() is not None:
                        raise AssertionError((work / "server.log").read_text())
                    await asyncio.sleep(0.025)
            else:
                raise AssertionError("CLIP did not begin accepting connections")
            try:
                yield ws, url, port
            finally:
                await ws.close()
                proc.send_signal(signal.SIGINT)
                if proc.wait(timeout=4) != 0:
                    raise AssertionError((work / "server.log").read_text())
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


async def receive(ws):
    return json.loads(await asyncio.wait_for(ws.recv(), 5))


class ClipWebSocketTest(unittest.IsolatedAsyncioTestCase):
    async def test_requests(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            public = work / "assets" / "public"
            public.mkdir(parents=True)
            async with serve(CLIP, work) as (first, url, port):
                async with connect(url, subprotocols=["codedog-request"]) as second:
                    sent = []

                    async def request(message):
                        await first.send(message)
                        sent.append(message)
                        return await receive(first)

                    info = await request(":info")
                    self.assertEqual(info["build_status"], "no_newer_project_sources")
                    self.assertTrue(info["compiled"])
                    version = re.search(r'^Version\s*=\s*"([^"]+)"',
                                        (ROOT / "Proteus.Lib.dog").read_text(), re.MULTILINE)[1]
                    self.assertEqual(info["engine_version"], version)
                    self.assertTrue(info["clip_version"])
                    self.assertEqual(await request(":models"), {"models": []})

                    # Fragmented, larger than the transport receive buffer, then pipelined.
                    fragments = [" " * 10000 + "++(\n", "*4+2 *3+1)"]
                    await first.send(fragments)
                    await first.send("_ = 8")
                    await second.send("_ = 9")
                    sent.extend(["".join(fragments), "_ = 8", "_ = 9"])
                    for ws, value in [(first, "*6+3"), (first, "8"), (second, "9")]:
                        self.assertEqual(await receive(ws), {"status": "complete", "result": value,
                                                              "diagnostics": []})
                    err = await request("1\n2")
                    self.assertEqual(err["status"], "syntax_error")
                    self.assertIsNone(err["result"])
                    self.assertIn("source:2:1", " ".join(err["diagnostics"]))
                    rejected = await request("(.mod 12 0)")
                    self.assertEqual(rejected["status"], "rejected")
                    self.assertTrue(rejected["diagnostics"])
                    self.assertEqual((await request("(.positive-multiple _ 12)"))["status"], "partial")

                    (public / "sample.pr").write_text("{ 42 }")
                    (public / "bad.pr").write_text("{")
                    (work / "private.pr").write_text("999")
                    (public / "outside.pr").symlink_to(work / "private.pr")
                    self.assertEqual((await request(":models"))["models"], ["bad.pr", "sample.pr"])
                    self.assertEqual((await request(":model sample.pr\n%W@[1]"))["result"], "42")
                    self.assertNotEqual((await request("%W@[1]"))["result"], "42")
                    broken = await request(":model bad.pr\n1")
                    self.assertEqual(broken["status"], "model_error")
                    self.assertTrue(broken["diagnostics"])
                    self.assertEqual((await request(":model outside.pr\n1"))["status"], "error")
                    log_lines = (work / "codeDog.log").read_text().splitlines()
                    prefix = "CLIP query: "
                    queries = [json.loads(line.split(prefix, 1)[1]) for line in log_lines if prefix in line]
                    self.assertCountEqual(queries, sent)
                    duplicate = await asyncio.create_subprocess_exec(
                        CLIP, "-m", "websocket", "-P", str(port), cwd=work,
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    try:
                        self.assertNotEqual(await asyncio.wait_for(duplicate.wait(), 3), 0)
                    finally:
                        if duplicate.returncode is None:
                            duplicate.kill()
                            await duplicate.wait()

                    with self.assertRaises(InvalidHandshake):
                        async with connect(url, origin="https://example.org"):
                            pass
                    await second.send(b"binary")
                    with self.assertRaises(ConnectionClosed):
                        await asyncio.wait_for(second.recv(), 2)
                    async with connect(url) as oversized:
                        await oversized.send(" " * (128 * 1024 + 1))
                        with self.assertRaises(ConnectionClosed):
                            await asyncio.wait_for(oversized.recv(), 2)
                    self.assertEqual((await request("_ = 7"))["result"], "7")

    async def test_render_references_and_packets(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            public = work / "assets" / "public"
            public.mkdir(parents=True)
            (public / "KernelKB.pr").write_text("{}")
            (public / "PublicKB.pr").write_text("{cube:{color:{hue:0}}}")
            (public / "shapes.pr").write_text("{#rig={cube:{color:{hue:0}}} #Sample=cube:{color:{hue:0}}}")
            cli = work / "cli"
            cli.mkdir()
            (cli / "assets").symlink_to(work / "assets", target_is_directory=True)
            async with serve(CLIP, work) as (ws, _, _):
                async def render(command):
                    await ws.send(command)
                    return await receive(ws)

                cmd = ":model PublicKB.pr\n:render"
                reply = await render(cmd + " %W@[1]")
                self.assertEqual(reply["status"], "complete", reply)
                saved = reply["result"]
                self.assertEqual(saved["kind"], "3d")
                self.assertNotIn("packet_base64", saved)
                image = Path(saved["path"]).read_bytes()
                self.assertEqual(image[:8], b"\x89PNG\r\n\x1a\n")
                self.assertEqual(saved["bytes"], len(image))

                for ref in ("#rig", "%Sample"):
                    named = await render(":model shapes.pr\n:render " + ref)
                    self.assertEqual(named["result"], saved, named)

                info = (await render(cmd + " --packet %W@[1]"))["result"]
                packet = base64.b64decode(info["packet_base64"], validate=True)
                self.assertEqual(info["path"], saved["path"])
                extracted = subprocess.run([CLIP, "-m", "extract"], cwd=cli, input=packet,
                                           capture_output=True, check=True, timeout=10)
                self.assertEqual(extracted.stdout, image)

                run = subprocess.run([CLIP, "-m", "render", "--packet", "yes"], cwd=cli,
                                     input=b"%W@[1]\n", capture_output=True, check=True, timeout=10)
                self.assertEqual(run.stdout, packet + b"\n")
                local = subprocess.run([CLIP, "-m", "command"], cwd=cli, input=b":render %W@[1]\nquit\n",
                                       capture_output=True, check=True, timeout=10)
                self.assertIn(str(cli / "renders" / Path(saved["path"]).name).encode(), local.stdout)

                # A stream command runs while its manual input stream is still open.
                master, slave = pty.openpty()
                try:
                    with subprocess.Popen([CLIP, "-m", "stream"], cwd=cli, stdin=slave,
                                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
                        os.write(master, b":render %W@[1]\nquit\n")
                        try:
                            stdout, _ = proc.communicate(timeout=10)
                        finally:
                            if proc.poll() is None:
                                proc.kill()
                                proc.communicate()
                        self.assertIn(str(cli / "renders" / Path(saved["path"]).name).encode(), stdout)
                finally:
                    os.close(master)
                    os.close(slave)

                for source, kind in (("tube:{length:3 diameter:1 gauge:0.15}", "3d"),
                                     ("cylinder:{}", "3d"), ("{parts:{cube:{} cylinder:{}}}", "3d"),
                                     ("42", "text"), ("{thing:'note'}", "text")):
                    with self.subTest(source=source):
                        reply = await render(":render " + source)
                        self.assertEqual(reply["status"], "complete", reply)
                        self.assertEqual(reply["result"]["kind"], kind)
                        self.assertNotEqual(Path(reply["result"]["path"]).read_bytes(), image)
                # The cube completely encloses this blue tube, including both end caps.
                occluded = await render(":render {parts:{cube:{color:{hue:0}} "
                                        "tube:{length:0.8 diameter:0.4 gauge:0.05 color:{hue:4}}}}")
                self.assertEqual(occluded["result"]["path"], saved["path"])
                blue = await render(":render cube:{color:{hue:4}}")
                self.assertNotEqual(blue["result"]["path"], saved["path"])
                before = set((work / "renders").iterdir())
                for source in ("", "%missing", "tube:{length:3 diameter:1 gauge:2}",
                               "tube:{length:_ diameter:1 gauge:0.1}",
                               "cube:{thing:{location:{xloc:'x' yloc:'y' zloc:'z'} "
                               "orientation:{xrot:_ yrot:_ zrot:_}}}", "1 2"):
                    with self.subTest(source=source):
                        reply = await render(":render " + source)
                        self.assertIsNone(reply["result"])
                        self.assertTrue(reply["diagnostics"], reply)
                self.assertEqual(set((work / "renders").iterdir()), before)

    async def test_build_status_for_relocated_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build = root / "LocalBuild"
            build.mkdir()
            binary = build / "clip"
            shutil.copy2(CLIP, binary)
            (build / "ws-deps").symlink_to(CLIP.parent / "ws-deps", target_is_directory=True)
            async with serve(binary, build) as (ws, _, _):
                await ws.send(":info")
                self.assertEqual((await receive(ws))["build_status"], "built_unchecked")
                # Reproduce a checkout modified after compilation without touching the real one.
                for name in ("clip.dog", "Proteus.Lib.dog", "ClipPacketIO.Lib.dog",
                             "ClipWebSocket.Lib.dog", "ClipWebSocket.Linux.Lib.dog",
                             "ClipRender.Lib.dog", "ClipRender.Linux.Lib.dog"):
                    path = root / name
                    path.write_text("#include Changed.dog\n" if name == "clip.dog" else "")
                    os.utime(path, (1, 1))
                changed = root / "Changed.dog"
                changed.touch()
                newer = binary.stat().st_mtime + 10
                os.utime(changed, (newer, newer))
                await ws.send(":info")
                self.assertEqual((await receive(ws))["build_status"], "rebuild_needed")


if __name__ == "__main__":
    unittest.main()
