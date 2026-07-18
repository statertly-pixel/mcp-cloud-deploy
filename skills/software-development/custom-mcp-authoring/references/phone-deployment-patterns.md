# Phone MCP Deployment Patterns

Reference for deploying MCP servers on Android phones via Termux for use with Kelivo or other mobile AI agents.

## Termux Setup Sequence

```bash
# Fresh install:
pkg update && pkg upgrade -y
pkg install python git -y
pip install mcp
pkg install termux-api   # For GPS, SMS, notification access
termux-setup-storage     # Link /sdcard → ~/storage/shared/
```

## Kelivo Architecture

Kelivo stores all configuration under `/sdcard/kelivo/`:

| File | Purpose | Editable? |
|------|---------|-----------|
| `MANIFEST.json` | Export metadata (Hermes→Kelivo import record) | Read-only |
| `VIVICA_SOUL.md` | System prompt / agent personality definition | Yes (restart needed) |
| `MEMORY.json` | Agent persistent memory | ❌ Do not edit |
| `USER_PROFILE.json` | User identity and preferences | Yes |
| `SKILLS_INDEX.json` | Index of all available skill files | Yes (register new skills) |
| `skills/*.md` | Individual skill definitions | Yes (add/remove) |

## Skill File Format (for /sdcard/kelivo/skills/)

```markdown
# skill-name

**Category:** category-name
**Description:** One-line description of when to use this skill

## Tool Summary
| Tool Name | Description |
|-----------|-------------|
| `tool_name` | What it does |

## Usage Examples
\```
tool_name(param="value")
\```
```

After adding a skill file, update `SKILLS_INDEX.json` to register it:

```json
{"name": "skill-name", "category": "category-name", "description": "..."}
```

## Known Phone MCP Implementations

### 1. GPS Location MCP
- **File**: `/sdcard/hermes-mcp/gps_mcp/gps_server.py`
- **GPS source**: `termux-location -p gps` (GPS hardware) with ADB fallback
- **Reverse geocode**: Nominatim OSM API
- **Map providers**: Amap, Google Maps, OpenStreetMap
- **Tools**: get_current_location, get_map_url, search_nearby, get_location_info

### 2. Emotion Temperature MCP
- **File**: `/sdcard/hermes-mcp/emotion_mcp/emotion_server.py`
- **Engine**: 8 neurotransmitter simulation (dopamine, serotonin, cortisol, oxytocin, adrenaline, endorphin, norepinephrine, GABA)
- **Emotion dimensions**: pleasure, arousal, dominance, intimacy, stress
- **Interaction types**: 13 types (greeting, praise, care, joke, sad, angry, missing, surprise, comfort, affection, etc.)
- **Tools**: get_emotion_temperature, express_feeling, affect_emotion, get_emotion_history, get_personality_profile, set_personality_trait, reset_emotion, get_emotion_insight

### 3. FlClash Proxy Control MCP
- **File**: `/sdcard/hermes-mcp/flclash_mcp/flclash_server.py`
- **Clash API**: `127.0.0.1:9090` (REST)
- **Blocked sites**: 200+ domains across 11 categories
- **Tools**: auto_route, check_site, add_proxy_rule, add_direct_rule, get_clash_status, get_proxy_groups, switch_proxy_node

### 4. Huawei Health MCP
- **File**: `/sdcard/hermes-mcp/health_mcp_server.py`
- **Backends**: Mock (default), Gadgetbridge SQLite, Huawei Health Kit Cloud API
- **Gadgetbridge DB**: Required for local Fit 4 data (EXPORT from Gadgetbridge)
- **Cloud API**: Requires Huawei Developer Account + Health Kit enabled
- **Tools**: get_heart_rate, get_sleep_data, get_spo2, get_steps, get_stress, get_temperature, get_workout_history, get_health_summary

### 5. android-remote-control-mcp (third-party)
- **GitHub**: danielealbano/android-remote-control-mcp (⭐149)
- **APK install**: No Termux needed, runs as native Android app
- **Tools**: 56 MCP tools across 13 categories
- **Features**: Screen control, app management, camera, notifications, clipboard, file operations
- **Transport**: HTTP with optional Cloudflare/ngrok tunnel

## Raw Socket MCP Server (LoverConnect Pattern)

After extensive testing in this session, the **LoverConnect raw socket pattern** is the preferred approach for Termux MCP servers. Zero dependencies, pure Python stdlib.

**Key differences from SSE/HTTP servers:**
1. **No path routing** — any POST at any URL triggers the same handler (LoverConnect doesn't check URL path)
2. **Empty body = initialize** — Kelivo sends `Content-Length: 0` as discovery. Server MUST return valid initialize response for empty bodies
3. **Raw socket** — `socket.accept()` + `makefile("rb").readline()`, not `HTTPServer`. Avoids all ThreadingMixIn/SSE-keepalive issues
4. **Plain HTTP response** — no SSE, no streaming
5. **Protocol version** — use `"2025-03-26"` (LoverConnect's), not `"2024-11-05"`

**Complete template:**

```python
#!/usr/bin/env python3
import json, sys, threading, socket

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8686

def handle(body):
    if not body:
        return {"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-03-26",
            "capabilities":{"tools":{"listChanged":False}},
            "serverInfo":{"name":"mcp-server","version":"1.0"}}}
    try: msg = json.loads(body)
    except: return {"jsonrpc":"2.0","id":1,"error":{"code":-32700,"message":"Parse error"}}
    i=msg.get("id",1); m=msg.get("method","")
    if m=="initialize":
        return {"jsonrpc":"2.0","id":i,"result":{"protocolVersion":"2025-03-26",
            "capabilities":{"tools":{"listChanged":False}},"serverInfo":{"name":"mcp-server","version":"1.0"}}}
    if m=="notifications/initialized": return None
    if m=="tools/list":
        return {"jsonrpc":"2.0","id":i,"result":{"tools":[
            {"name":"tool1","description":"desc","inputSchema":{"type":"object","properties":{}}},
        ]}}
    if m=="tools/call":
        p=msg.get("params",{}); n=p.get("name",""); a=p.get("arguments",{})
        return {"jsonrpc":"2.0","id":i,"result":{"content":[{"type":"text","text":json.dumps({"ok":True})}]}}
    return {"jsonrpc":"2.0","id":i,"result":{}}

s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
try: s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
except: pass
s.bind(("0.0.0.0", PORT)); s.listen(5)
print(f"MCP Server on http://0.0.0.0:{PORT}", file=sys.stderr)

while True:
    c, a = s.accept()
    def h(c=c):
        try:
            f = c.makefile("rb")
            rl = f.readline()
            if not rl: return
            cl = 0
            while True:
                l = f.readline()
                if not l or l == b"\r\n": break
                if l.lower().startswith(b"content-length"):
                    cl = int(l.split(b":")[1].strip())
            body = f.read(cl).decode() if cl > 0 else ""
            resp = handle(body)
            if resp:
                js = json.dumps(resp, ensure_ascii=False)
                c.sendall(f"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n"
                          f"Access-Control-Allow-Origin: *\r\n"
                          f"Content-Length: {len(js)}\r\n\r\n{js}".encode())
            c.close()
        except: c.close()
    threading.Thread(target=h, daemon=True).start()
```

**Design notes from LoverConnect source (McpService.kt):**
- Socket bound to `0.0.0.0` (all interfaces) — not just `localhost` or `127.0.0.1`
- `makefile("rb")` with `readline()` matches Java's `BufferedReader` pattern
- Empty body returns initialize — this is how Kelivo discovers the server
- Thread per connection (`ThreadingMixIn` not needed — manual threading is simpler and more transparent)
- No SSE support needed — pure request-response HTTP

## ⚠️ Kelivo MCP Config Format (CRITICAL — NOT Claude Desktop Format)

Kelivo's internal MCP config is **NOT** the standard Claude Desktop format (`command`/`args`/`env`). It uses a JSON structure with **UUID keys**, a `streamableHttp` transport type, and a `baseUrl` endpoint. This config lives inside Kelivo's private app data (`/data/data/com.psyche.kelivo/`) and is NOT accessible via file system without root.

### Config Structure (Exact)

```json
{
  "b4a1fb51-6984-4123-b15c-f96638bfff07": {
    "name": "心跳",
    "type": "streamableHttp",
    "description": "",
    "isActive": true,
    "baseUrl": "http://192.168.1.170:5000/mcp",
    "tools": [
      {
        "enabled": true,
        "name": "get_battery",
        "description": "获取电池状态",
        "params": [],
        "schema": {"type": "object", "properties": {}}
      }
    ],
    "headers": {}
  }
}
```

Key differences from Claude Desktop format:
- **UUID keys** — Each server gets a unique UUID, not a semantic name. The key doubles as the server's identity in Kelivo's internal DB.
- **`tools` array** — Each tool has `enabled`, `name`, `description`, `params`, `schema`. Populated automatically when Kelivo connects and calls `tools/list`.
- **`headers`** — Optional custom HTTP headers object.
- **No `command`/`args`** — Servers use HTTP transport exclusively (no stdio subprocess spawning).
- **`type: "streamableHttp"`** — Fixed value. Must NOT be `"stdio"`.
- **`baseUrl`** — HTTP endpoint, not a file path.

### Kelivo Transport Types

Kelivo supports TWO transport types for HTTP MCP servers. Set `"type"` accordingly in the JSON config:

| Type | When to Use | Protocol |
|------|-------------|----------|
| `"streamableHttp"` | Remote/cloud MCP servers (e.g. Modelscope-hosted) | MCP Streamable HTTP |
| `"sse"` | **Local MCP servers** (Termux, LAN) | MCP SSE over HTTP |

**⚠️ For local Termux servers, ALWAYS use `"sse"`**. The `streamableHttp` type has been observed to fail with local servers on ColorOS/Android 16.

### LAN IP vs localhost on Android

**Critical finding**: On ColorOS/OxygenOS (OnePlus, OPPO), Kelivo may fail to connect to `127.0.0.1` or `localhost` ports opened by Termux, but **will connect to the LAN IP** (`192.168.1.x`).

```json
// ❌ May fail on ColorOS
"baseUrl": "http://127.0.0.1:8686"

// ✅ Works
"baseUrl": "http://192.168.1.170:8686"
```

To find the phone's LAN IP, check Wi-Fi settings or run:
```bash
adb shell ip -4 addr show wlan0 | grep inet
```

### MCP Package Install Failure in Termux (pydantic-core)

The `mcp` Python package (`pip install mcp`) requires `pydantic-core` which needs Rust compilation. Termux does not have Rust by default, causing:

```
ERROR: Failed to build 'pydantic-core' when installing build dependencies for pydantic-core
maturin: Encountered error while generating package metadata
```

**Solutions** (in order of preference):
1. **Pure Python stdlib server** (recommended) — See template below. Zero pip dependencies.
2. **Install Rust** — `pkg install rust binutils && pip install mcp` (adds ~200MB)
3. **Use pre-built wheels** — Not available for Termux's Python 3.14 on arm64.

### Server Must Speak Proper MCP Protocol

⚠️ **Critical**: The server at `baseUrl` MUST implement the MCP protocol, not just return JSON. `streamableHttp` transport expects:

1. **Initialize handshake** — Kelivo sends `POST` with JSON-RPC `initialize` message
2. **tools/list** — Kelivo calls `tools/list` to discover available tools
3. **tools/call** — Kelivo sends `tools/call` with tool name + arguments

A simple HTTP server that returns JSON on `GET` requests will show as "connected" but **no tools will appear** (count shows `0/0`).

**Minimum working MCP HTTP server using FastMCP**:

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("my-server")

@mcp.tool()
def my_tool(param: str) -> str:
    """Tool description (becomes tool description in Kelivo)"""
    return json.dumps({"result": param})

if __name__ == "__main__":
    # Run with SSE transport (Kelivo supports this)
    mcp.run(transport="sse")
```

**Transport options**:
- **SSE** (`transport="sse"`) — Kelivo supports this. Set type to `"sse"` not `"streamableHttp"`.
- **streamable-http** — Newer, requires `mcp` package v1.2+. Not all Kelivo versions support it.
- **stdio** — NOT supported by Kelivo. Cannot spawn subprocesses.

**Workaround for existing simple HTTP servers**: Run FastMCP with SSE transport:
```bash
python server.py sse
```
Then in Kelivo, set type to `"sse"` and `baseUrl` to the SSE endpoint.

## MCP Package Installation Failure in Termux

The `mcp` Python package (`pip install mcp`) fails in Termux because `pydantic-core` requires Rust compilation, which is not available in Termux by default.

### Error Signatures
```
ERROR: Failed to build 'pydantic-core' when installing build dependencies
maturin: Encountered error while generating package metadata
```

### Workaround: Pure Python stdlib MCP Server

Write MCP servers using ONLY Python standard library (`http.server`, `json`, `socketserver.ThreadingMixIn`). Zero pip dependencies.

**Template — SSE Server with ThreadedHTTPServer**:

```python
#!/usr/bin/env python3
import json, sys, time, uuid, threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn
from urllib.parse import urlparse

class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    allow_reuse_address = True
    daemon_threads = True

class MCPHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args): pass
    
    def _json(self, data, code=200):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode())
    
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()
    
    def do_GET(self):
        p = urlparse(self.path).path
        if p == "/sse":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(f"event: endpoint\ndata: /messages\n\n".encode())
            self.wfile.flush()
            # Keep SSE connection alive — ThreadingMixIn handles concurrency
            while True:
                try:
                    time.sleep(15)
                    self.wfile.write(": keepalive\n\n".encode())
                    self.wfile.flush()
                except:
                    break
        elif p == "/health":
            self._json({"status": "ok", "service": "emotion-mcp"})
        else:
            self._json({"error": "not_found"}, 404)
    
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length else b"{}"
        try:
            msg = json.loads(body)
        except:
            msg = {}
        req_id = msg.get("id")
        method = msg.get("method", "")
        
        # Notifications have id=null — respond with empty 202
        if req_id is None:
            self.send_response(202)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            return
        
        if method == "initialize":
            self._json({"jsonrpc": "2.0", "id": req_id, "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "my-server", "version": "1.0"}
            }})
        elif method == "tools/list":
            self._json({"jsonrpc": "2.0", "id": req_id, "result": {"tools": [
                {"name": "my_tool", "description": "Does something",
                 "inputSchema": {"type": "object", "properties": {
                     "param": {"type": "string"}
                 }, "required": ["param"]}}
            ]}})
        elif method == "tools/call":
            params = msg.get("params", {})
            name = params.get("name", "")
            args = params.get("arguments", {})
            result = {"content": [{"type": "text", "text": json.dumps({"ok": True})}]}
            self._json({"jsonrpc": "2.0", "id": req_id, "result": result})
        elif method in ("notifications/initialized", "notifications/cancelled"):
            self._json({"jsonrpc": "2.0", "id": req_id, "result": {}})
        else:
            self._json({"jsonrpc": "2.0", "id": req_id, "result": {}})

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8686
    server = ThreadedHTTPServer(("0.0.0.0", port), MCPHandler)
    print(f"MCP SSE server on :{port}", file=sys.stderr)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped", file=sys.stderr)
```

**Critical implementation notes**:
- MUST use `ThreadingMixIn` — single-threaded `HTTPServer` blocks on the SSE keepalive loop
- SSE keepalive (`while True: time.sleep(15); wfile.write(...)`) must stay connected for the entire session
- The `/messages` POST endpoint handles JSON-RPC `initialize`, `tools/list`, `tools/call`
- May deploy to Termux without `pip install` of any kind — pure stdlib

## Kelivo Backup Recovery via WebDAV

Kelivo backups are stored on Jianguoyun WebDAV at `/dav/kelivo_backups/`. The backup is a ZIP containing:
- `settings.json` — Complete Kelivo configuration including ALL MCP server definitions with UUIDs, tool schemas, and endpoint URLs
- `chats.json` — Full chat history with user/assistant messages
- `avatars/` — Assistant avatar images
- `upload/` — Uploaded files

**Credentials**: (from memory/webdav_backup.py)
- URL: `https://dav.jianguoyun.com/dav/`
- Username: `statertly@outlook.com`
- Password: stored in `~/AppData/Local/hermes/scripts/webdav_backup.py`

**Recovery workflow**:
```bash
# 1. List backups
curl -u "user:pass" -X PROPFIND "https://dav.jianguoyun.com/dav/kelivo_backups/" -H "Depth: 1"

# 2. Download latest
curl -u "user:pass" -o kelivo_backup.zip "https://dav.jianguoyun.com/dav/kelivo_backups/kelivo_backup_TIMESTAMP.zip"

# 3. Extract
unzip -o kelivo_backup.zip -d kelivo_restore/

# 4. The settings.json contains MCP server definitions that can be
# reconstructed if the in-app config gets corrupted.
```

## ADB Keyevent Typing (For Chinese Keyboard Environments)

When the phone has a Chinese IME keyboard active, `adb shell input text` gets intercepted by the keyboard suggestion bar and produces garbled output. Use `keyevent` codes instead:

### Correct Android Keycodes (Letter Keys)

| Letter | Keycode | Letter | Keycode | Letter | Keycode |
|--------|---------|--------|---------|--------|---------|
| A | 29 | B | 30 | C | 31 |
| D | 32 | E | 33 | F | 34 |
| G | 35 | H | 36 | I | 37 |
| J | 38 | K | 39 | L | 40 |
| M | 41 | N | 42 | O | 43 |
| P | 44 | Q | 45 | R | 46 |
| S | 47 | T | 48 | U | 49 |
| V | 50 | W | 51 | X | 52 |
| Y | 53 | Z | 54 |

### Special Keys

| Key | Keycode | Purpose |
|-----|---------|---------|
| Space | 62 | Separate command tokens |
| Enter | 66 | Execute command |
| Minus (-) | 69 | pkg install python -y |
| Slash (/) | 76 | File paths |
| Period (.) | 56 | File extensions |
| Del | 67 | Delete character |

### Typing Commands Character by Character

```python
import subprocess, time
ADB = "/path/to/adb.exe"

def send_key(code):
    subprocess.run([ADB, "shell", f"input keyevent {code}"], capture_output=True)
    time.sleep(0.08)

def key_for(c):
    if c == ' ':        send_key(62)
    elif c == '-':      send_key(69)
    elif c == '/':      send_key(76)
    elif c == '.':      send_key(56)
    elif c == '_':      subprocess.run([ADB, "shell", "input text _"], capture_output=True)
    else:
        code = ord(c.upper()) - ord('A') + 29
        if 29 <= code <= 54: send_key(code)

def type_line(text):
    for c in text: key_for(c)
    send_key(66)
    time.sleep(0.5)
```

### Commands That Work Reliably

These use only letters, space, and hyphen — keyevent-safe:
```bash
pkg update
pkg install python -y
pip install mcp
cd /sdcard
ls
```

### Commands That FAIL

- `~/` (tilde + slash) — Chinese keyboard intercepts the `/`, producing garbled path
- Underscore (`_`) — needs `input text "_"` workaround
- Ampersand (`&`), pipe (`|`), redirect (`>`) — use scripts on sdcard instead

**Workaround**: Use full absolute paths instead of `~`:
```bash
# Instead of: cp ~/hermes-mcp/file.py ~/other/
# Use full path:
cp /data/data/com.termux/files/home/hermes-mcp/file.py $HOME/other/
```

## Common Pitfalls

### Termux Process Gets Killed
Android's battery optimization kills Termux background processes. Fix:
- Settings → Apps → Termux → Battery → "Unrestricted"
- Settings → Apps → Termux → "Allow background activity"

### ADB Install Blocked on ColorOS
ColorOS/OxygenOS shows a confirmation dialog for ADB installs even with `install_non_market_apps=1`. Use session-based install:
```bash
adb shell pm install-create -r -t -S <size>
adb shell pm install-write -S <size> <session_id> name.apk /data/local/tmp/name.apk
adb shell pm install-commit <session_id>
```
Then check phone for confirmation dialog.

### Clash API Port Conflict
FlClash may use ports other than 9090. Verify with:
```bash
adb shell netstat -tlnp | grep clash
```
Common ports: 9090, 7890 (proxy), 10156-10157 (API)

### Termux:API Permission
After installing Termux:API, run once manually:
```bash
termux-location -p gps
```
The phone will ask for location permission. Accept it, then the MCP can use GPS.

### ADB Broadcast to Termux Requires Special Permission
`am broadcast` / `am startservice` to Termux's `RunCommandService` requires `com.termux.permission.RUN_COMMAND`, which ADB shell does not have by default. The only reliable way to type commands in Termux from ADB is via `input text` / `input keyevent` when Termux is the foreground app.

### Termux Command Syntax Gotchas
Termux commands are space-sensitive and case-sensitive:
```
pkg update          ✅  correct
pkgupdate           ❌  no such command (typed without space)
pkg Update          ❌  case-sensitive
```

### VIVICA_SOUL.md Optimization (System Prompt)
The file `/sdcard/kelivo/VIVICA_SOUL.md` is Kelivo's system prompt. Adding MCP awareness here teaches the agent when and how to use MCP tools. Add as the last capability entry before `## 工作流偏好`:

```markdown
## 核心能力域
...
6. **MCP 工具扩展** — 通过 MCP 服务端获取 GPS 定位、控制 FlClash 代理切换、
   感知情绪温度。自动按需调用 GPS/FlClash/Emotion 等 MCP 工具。
```

### FlClash Optimized Config
Push an optimized Clash configuration to `/sdcard/Download/flclash_optimized.yaml`:
- **URL-Test proxy group** (180s interval, 50ms tolerance, lazy mode)
- **Fallback group** as backup (120s health check)
- **Banking app bypass** via PROCESS-NAME rules: `cmb.pb`, `com.android.bankabc`, etc.
- **Direct rules** for Chinese domestic sites (QQ, Alipay, Taobao, etc.)
- **TUN mode** with `system` stack for best VPN compatibility

Import in FlClash: Config → Import → Select file → Assign nodes to proxy groups.

### Using Settings Backup for MCP Recovery
When Kelivo's MCP config gets corrupted (shows "未连接" with 0/0 tools), the WebDAV backup's `settings.json` contains the exact server definitions with full tool schemas. This is the most reliable recovery path — faster than re-adding servers one by one.
### SSE Connection Timeout with Kelivo

If Kelivo reports `SSE connection: Connection timed out (errno 110)` or `Connection refused (errno 111)`:
- The MCP server MUST use `ThreadingMixIn` — single-threaded servers block on the SSE keepalive and can't accept subsequent POST requests
- Verify with `ss -tlnp | grep <port>` or install `iproute2` via `pkg install iproute2`
- The server must be listening on `0.0.0.0` not `127.0.0.1`
- In Kelivo's config, use **LAN IP** (`192.168.x.x`) not `127.0.0.1` — ColorOS blocks cross-app localhost connections
- Verify the server process stays alive: `ps aux | grep python` — if it started then vanished, check for Python errors by running without `&`/nohup first
- Port may be in TIME_WAIT after a crash; use a different port (e.g. 9898) to rule this out
