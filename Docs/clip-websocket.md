# CLIP WebSocket mode

From the Proteus checkout on Linux, build CLIP with CodeDog commit `70ab5ea`
or later for `webServer.serveRequests`. The Linux build uses
`libwebsockets-dev` and `libpango1.0-dev` (Pango/Cairo) for headless PNG output. Start the resulting executable from its asset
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

The listener writes each complete request to `codeDog.log` in its working
directory before dispatch. Each `CLIP query: ` entry contains the request as a
single JSON string, including any model selection and escaped line breaks.
From the checkout, run `tail -F LocalBuild/codeDog.log` to follow the service.

| Message | Reply |
|---|---|
| A Proteus infon, e.g. `++(&{*4+2 *3+1} *2+1)` | Evaluation status, printable value and diagnostics. This example returns `*7+4`. |
| `:info` | Engine and CLIP versions, build status relative to the Proteus checkout, and the compile date/time embedded in the executable. |
| `:models` | Sorted public model file IDs, or an empty array when no models are installed. |
| `:model KernelKB.pr` followed by a newline and `turn-degrees(1/4)` | Evaluation in the selected model. The current public kernel gives `turn-degrees(1/4):90`. |
| `:model loaded:<id>` followed by a newline and the query or render command | Use a private snapshot published by the connector’s `load_model` tool. Pass the complete returned model ID. |
| `:render cube:{}` | Save a PNG and return its absolute workstation path, byte count, MIME type and render kind (`3d` or `text`). |
| `:render --packet cube:{}` | Save the same PNG and include its length-specified Proteus string in `result.packet_base64`. |

### Render a model or instance

Use a model reference such as `#rubix-core`, an individual reference such as
`%Sample`, or a call or selection you would evaluate. Prefix
the request with `:model <public ID>` and a newline to look up a reference in
that model. For example, send the following as one WebSocket message.

```text
:model KernelKB.pr
:render --packet #rubix-core
```

The workstation writes to `renders/` in CLIP's working directory. The PNG
content determines the filename, so repeating a render reuses the path.
3D snapshots use CodeDog’s Render3D meshes, local poses and nested parts.
A tube takes its length, outside diameter and wall thickness (`gauge`) from
the model. The camera fits the assembly in a 640×480 frame. Ordinary values
are typeset as text. A missing required dimension or unresolved reference
returns a diagnostic. A wholly unplaced top-level model is drawn in its own
coordinate frame.

In command mode or at the interactive stream prompt, enter
`:render REFERENCE` or `:render --packet REFERENCE`. For a standalone
command, run from the asset directory’s parent, for example:

```sh
./clip -m render -r 'rubix-cube-spindle(0,0,red,0)'
./clip -m render -r 'rubix-cube-spindle(0,0,red,0)' --packet yes > spindle.pr
./clip -m extract -i spindle.pr > spindle.png
```

Render mode also accepts the reference from standard input. Its standard
output contains the path or the packet. Progress and diagnostics go to
standard error. The binary Proteus string begins with three single quotes,
the decimal PNG byte count and a newline, followed by the exact PNG bytes,
a newline, three single quotes and the eight-digit CRC-32C. WebSocket JSON
carries the whole packet as base64 so all bytes survive UTF-8 transport.
If the encoded packet exceeds the reply limit, the result includes the saved
path and a diagnostic.
`clip -m extract` verifies the packet and writes the original PNG.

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
with the listener's exact HTTP origin.

Run `python3 Tests/clip_websocket.py` from the repository root to exercise
the built listener. The test uses the Python `websockets` client and temporary
model files.

## Connect an MCP client over HTTP

The [Python adapter](../Examples/clip_websocket_mcp.py) serves Streamable HTTP
at `http://127.0.0.1:7682/mcp`. It forwards tool calls to the running CLIP
WebSocket on port 7681. From the checkout, install the dependencies once
and run the adapter.

```sh
python3 -m venv LocalBuild/clip-mcp-venv
LocalBuild/clip-mcp-venv/bin/python -m pip install 'mcp>=1.30,<2' 'websockets>=15,<16'
LocalBuild/clip-mcp-venv/bin/python Examples/clip_websocket_mcp.py
```

The tools are `load_model(source, base_model=None, source_path=None)`,
`evaluate_proteus(source, model=None)`, `engine_info()`,
`list_models()`, and `render_proteus(reference, model=None)`.
For example, ask ChatGPT to **render #rubix-core from KernelKB.pr and attach
the PNG**. On success the tool includes the original PNG as a named binary
MCP resource, together with its filename, MIME type, byte count and render
kind. MCP clients can also retrieve the same file with `resources/read` at
the returned `clip://renders/…` URI. A failed render returns diagnostics.

The adapter reads the saved file from CLIP’s render directory on the
workstation. It defaults to `LocalBuild/renders`. Set `CLIP_RENDER_DIR` if
the WebSocket service uses a different working directory.

### Work on a private model

Send one complete Proteus document to `load_model`. Use the returned
`model_id` in any number of evaluation or render calls, including from a
later chat. For example:

```text
load_model(source="{#bench-angle(turn)=turn-degrees(%turn) #bench-spindle={thing, parts:*1+{rubix-cube-spindle(0,0,red,*4+0)}}}", base_model="KernelKB.pr")
evaluate_proteus(source="bench-angle(1/4)", model="<returned model_id>")
render_proteus(reference="#bench-spindle", model="<same model_id>")
```

The query returns `bench-angle(1/4):90`, and the render attaches a PNG.
Omitting `base_model` starts with an empty world. An installed model ID
or a previous upload ID supplies the starting definitions. Adding a new
world document makes it the target of `%W`.

For an edit to an existing World file, set `source_path` to its path
relative to `World/public/`, for example `Things/rubixCube.pr` with
`base_model="KernelKB.pr"`. CLIP uses the replacement wherever the kernel
inserts that file, preserving its relative imports. To test a complete
replacement kernel, pass `source_path="KernelKB.pr"` and omit `base_model`.
You can then use its returned ID as the base for a separate world document.

Each successful upload creates a new ID. CLIP stores the source and a copy
of the public `.pr` files on LightHigh, including the versions used by
`%INSERT`. Every query loads those files in a fresh worker. A failed upload
returns diagnostics and no ID. Snapshots survive restarts and live outside
the installed World tree in `LocalBuild/model-snapshots/`. If the services
run elsewhere, set the adapter's `CLIP_WORK_DIR` to the WebSocket service’s
working directory. `list_models()` lists the installed public models.

Here is a local HTTP request to evaluate one infon.

```sh
curl --noproxy '*' -sS http://127.0.0.1:7682/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"evaluate_proteus","arguments":{"source":"_ = 7"}}}'
```

The evaluation is in `result.structuredContent`, including the status, value
and diagnostics. Each call can select an installed model or a private snapshot.

For private access from hosted ChatGPT, configure the workstation's OpenAI
tunnel client with `--mcp-server-url http://127.0.0.1:7682/mcp`. Associate
the tunnel with the intended ChatGPT workspace and keep the tunnel client
running. In ChatGPT Plugins, choose **+ → Add custom MCP server → Tunnel**
and select that tunnel. Install the resulting plugin, then select it with
`@` in a new chat. [Secure MCP Tunnel guide](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels)

### Use the direct HTTPS endpoint on Infomage

In [ChatGPT Plugins](https://chatgpt.com/plugins), select **+ → Add custom
MCP server**. Use **Proteus CLIP** as the name and
`https://infomage.com/clip/mcp` as the Server URL. Select **OAuth** and
**Client ID Metadata Document** (CIMD) if prompted for a registration method.
Leave the client ID and secret fields empty. Create the plugin, then connect
or install it for your account. On the Infomage consent page, enter the
connection password from `~/.config/proteus-clip/connection-password` on the
workstation. Select the installed plugin with `@` in a chat and ask it to
evaluate `++(&{*4+2 *3+1} *2+1)`. The expected result is `*7+4`.
[ChatGPT connection guide](https://developers.openai.com/plugins/deploy/connect-chatgpt)

The [gateway](../Examples/clip_https/gateway.php) terminates OAuth on Infomage
and accepts bearer tokens issued specifically for this CLIP endpoint. It
forwards MCP through an SSH Unix socket private to the hosting account. The
workstation initiates that connection and evaluates the source. Both local
listeners bind to loopback. Check the workstation services with:

```sh
systemctl --user status proteus-clip-websocket proteus-clip-http proteus-clip-infomage
```

The services start at login. While the workstation is offline, authenticated
MCP requests receive a 503. The public front controller lives in the site's
`clip/` directory. The PHP gateway, Composer dependencies, connection password
verifier, and OAuth SQLite database live outside the web root in the hosting
account's private `~/.proteus-clip/` directory. The command
`php check-pkce.php` in the gateway source directory tests code exchange
against an in-memory database after `composer install`.
