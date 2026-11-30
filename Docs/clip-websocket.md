# CLIP WebSocket mode

From the Proteus checkout on Linux, build CLIP with CodeDog commit `70ab5ea`
or later for `webServer.serveRequests` and the system
`libwebsockets-dev` package. Start the resulting executable from its asset
directory's parent.

```sh
codeDog clip.dog
cd LocalBuild
./clip -m websocket
```

On a workstation with the Ubuntu development packages unpacked privately in
`LocalBuild/ws-deps`, rebuild from the repository root with the corresponding
include, link and runtime search paths.

```sh
ws_deps="$PWD/LocalBuild/ws-deps/usr"
CPATH="$ws_deps/include" LIBRARY_PATH="$ws_deps/lib/x86_64-linux-gnu" \
  LD_RUN_PATH='$ORIGIN/ws-deps/usr/lib/x86_64-linux-gnu' codeDog clip.dog
```

Connect a WebSocket client to `ws://127.0.0.1:7681/`. Use `--port 8787`
to change the port. The listener supports clients without a subprotocol and
clients requesting `codedog-request`. Ctrl-C stops it.

Send one UTF-8 text message per request. CLIP sends one JSON text message
back to that connection. Line breaks in source are preserved. Requests on a
connection receive replies in order.

| Message | Reply |
|---|---|
| A Proteus infon, e.g. `++(&{*4+2 *3+1} *2+1)` | Evaluation status, printable value and diagnostics. This example returns `*7+4`. |
| `:info` | Engine and CLIP versions, build status relative to the Proteus checkout, and the compile date/time embedded in the executable. |
| `:models` | Sorted public model file IDs, or an empty array when no models are installed. |
| `:model KernelKB.pr` followed by a newline and `turn-degrees(1/4)` | Evaluation in the selected model. The current public kernel gives `turn-degrees(1/4):90`. |

Sending `_ = 7` produces this reply.

```json
{"status":"complete","result":"7","diagnostics":[]}
```

A parse failure has status `syntax_error`, a null result and a diagnostic
including the source location. WorldManager also reports partial, waiting,
rejected and unsupported outcomes. A model-load failure has status
`model_error`. Listener or worker failures have status `error`.

Each evaluation starts with a fresh Agent. Put related statements in one
Proteus list to share declarations. Source alone uses an empty world.
`:model` selects a file under `LocalBuild/assets/public` for that request.
`PublicKB.pr` loads its sibling kernel first. Other files can be selected
individually. An installed file may still fail to parse or normalize.
The `:info` build status compares the running executable's modification time
with the CLIP and engine CodeDog sources in its checkout, including their
transitive includes. It reports `rebuild_needed` when a source is newer,
`no_newer_project_sources` when all checked files are at least as old as the
executable, and `built_unchecked` when the files are unavailable. This check
covers the Proteus project. The compile timestamp uses the compiler's local time.

The listener serves one evaluation at a time. The request limit is 128 KiB,
the evaluation deadline is 20 seconds, and the serialized evaluation reply
limit is 1 MiB. Oversized frames and binary messages close that connection.
CLIP accepts native clients without an Origin header and browser clients
with the listener's exact HTTP origin. This mode provides a local WebSocket
endpoint for client software. A hosted ChatGPT connector would require a
separate bridge.

Run `python3 Tests/clip_websocket.py` from the repository root to exercise
the built listener. The test uses the Python `websockets` client and temporary
model files.
