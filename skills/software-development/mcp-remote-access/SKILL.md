---
name: mcp-remote-access
description: "Expose desktop/stdio MCP servers to remote agents via HTTP streamableHttp transport — gateway pattern for mobile (Kelivo, Claude Mobile, etc.) to consume desktop tools"
version: 1.4.0
author: Vivica
tags: [mcp, gateway, network, bridge, streamable-http, remote, kelivo, windows, auto-start]
related_skills:
  - android-mcp-server
  - custom-mcp-authoring
  - computer-control-fullstack
  - deploy-open-source
---

# MCP Remote Access — Gateway Pattern

Make desktop-local MCP tools (computer-control, file system, etc.) accessible to **mobile/remote agents** via network HTTP. The gateway runs on the desktop as an HTTP server exposing the stdio MCP backend through the `streamableHttp` transport.

## When to Use

- **Phone agent** (Kelivo, Claude Mobile) needs to call **desktop tools** (screen control, OCR, window management, file ops)
- **Multiple agents** on the same LAN need to share a single MCP toolset
- **Testing/debugging** MCP servers from external clients without going through Hermes
- **CI/automation** needs to trigger desktop actions from another machine
- **Cloud migration**: Moving MCP services from a local Windows desktop to a Linux cloud server for always-on availability and off-LAN access from mobile clients

## Architecture

```
┌─ Remote (Phone/LAN) ──┐     ┌── Windows Desktop (Gateway) ─────────────────┐
│                        │     │                                              │
│  Kelivo / Mobile Agent │     │  mcp_gateway.py :8932                        │
│                        │     │  ┌──────────────────────────────┐            │
│  POST /mcp ────────────┼────►│  │ MCPBridge                   │            │
│  (JSON-RPC)            │     │  │  • handle initialize         │  spawns    │
│                        │     │  │  • forward tools/list        │─────►      │
│  ◄──── result          │     │  │  • forward tools/call        │  ┌─────────┤
│                        │     │  └──────────┬───────────────────┘  │ stdio  │
│                        │     │             │ stdin/stdout         │ MCP    │
│                        │     │             ▼                     │ Server │
│                        │     │  ┌────────────────────┐            │  • 43  │
│                        │     │  │ MCPSubprocess      │            │ tools  │
│                        │     │  │  • auto-restart    │            └────────┤
│                        │     │  │  • PYTHONPATH fix  │                    │
│                        │     │  └────────────────────┘                    │
│                        │     │  ┌────────────────────┐                    │
│                        │     │  │ HTTP Handler        │                    │
│                        │     │  │ • POST /mcp         │                    │
│                        │     │  │ • GET /health       │                    │
│                        │     │  │ • CORS all origins  │                    │
│                        │     │  └────────────────────┘                    │
└────────────────────────┘     └──────────────────────────────────────────────┘
```

## Approaches

### Approach D: Standalone MCP Server (Pure Stdlib, Zero-Dependency)

For lightweight MCP servers (emotion, personality, state machines) that don't need subprocess isolation or FastMCP, write a **standalone HTTP server** using only Python stdlib. This is the simplest deployment pattern — works on any Python 3.x, no `pip install` needed.

**When to use**: Backend is lightweight, no heavy imports, no blocking I/O, no pydantic. Good for emotion/personality engines, toggle switches, counters, and other stateful-but-small tools.

**When NOT to use**: Backend needs subprocess isolation, uses FastMCP/pydantic, or makes blocking network calls.

**Minimal template:**

```python
import json, os, socketserver
from http.server import BaseHTTPRequestHandler

TOOLS = [{"name":"get_my_tool","description":"...","inputSchema":{"type":"object","properties":{}}}]

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body=self.rfile.read(int(self.headers.get("Content-Length",0)))
        try: req=json.loads(body.decode("utf-8"))
        except: self._send(400,{"error":"Parse error"}); return
        m,rid=req.get("method",""),req.get("id")
        if m=="initialize":
            self._send(200,{"jsonrpc":"2.0","id":rid,"result":{"protocolVersion":"2024-11-05","capabilities":{"tools":{"listChanged":False}},"serverInfo":{"name":"My Server","version":"1.0.0"}}})
        elif m=="notifications/initialized":
            self._send(200,{"jsonrpc":"2.0"})
        elif m=="tools/list":
            self._send(200,{"jsonrpc":"2.0","id":rid,"result":{"tools":TOOLS}})
        elif m=="tools/call":
            p=req.get("params",{}); name,args=p.get("name",""),p.get("arguments",{})
            result=json.dumps({"status":"ok"}) if name=="get_my_tool" else "Unknown"
            self._send(200,{"jsonrpc":"2.0","id":rid,"result":{"content":[{"type":"text","text":result}]}})
    def _send(self,s,d):
        b=json.dumps(d).encode()
        self.send_response(s); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(b))); self.send_header("Access-Control-Allow-Origin","*"); self.end_headers(); self.wfile.write(b)

socketserver.ThreadingTCPServer(("0.0.0.0",8934),Handler).serve_forever()
```

**Key design decisions:**
- Use `ThreadingTCPServer` (not `TCPServer`) so concurrent clients don't block
- Always accept both `initialize` and `notifications/initialized`
- Return `tools` in capabilities during initialize so client knows to call tools/list
- CORS headers on all responses (mobile clients often send OPTIONS preflight)

Full working example (8-tool Emotion MCP server): `references/emotion-standalone-server.md`
Context-aware emotion engine with 10 tools: `references/context-aware-emotion-engine.md`

### Approach C: Unified Gateway — Aggregate Multiple Backends Behind One URL

When you have **multiple MCP servers** (computer-control, chrome-bridge, emotion) and need a **single endpoint**, use the Unified Gateway. The mobile agent gets one URL; the gateway routes each tool call to the correct backend.

**Architecture:**

```
Kelivo → POST / → Unified Gateway (:8933)
                    ├── get_emotion_* / affect_*    → EmotionEngine (in-process)
                    ├── chrome_navigate / chrome_*  → Chrome Bridge (:9224, HTTP proxy)
                    └── (all other tools)            → Computer-Ctrl (:8932, HTTP proxy)
```

Three backend integration strategies:

1. **In-process** — lightweight engine embedded directly (emotion, personality, state). Zero latency, no subprocess.
2. **HTTP proxy** — forward JSON-RPC to running HTTP backends via `urllib` (existing gateways, chrome bridge).
3. **Stdio subprocess** — spawn child process with auto-restart (isolation when HTTP unavailable).

**Router design (tool name dispatch):**

```python
EMOTION_TOOLS = {"get_emotion_temperature", "affect_emotion", "express_feeling",
                 "get_personality_profile", "get_emotion_insight", "set_personality_trait",
                 "observe_user_input", "get_emotion_history"}
CHROME_TOOLS  = {"chrome_navigate", "chrome_get_web_content"}

if method == "tools/call":
    name = req["params"]["name"]
    if name in EMOTION_TOOLS:        # in-process
        result = handle_emotion(name, args)
    elif name in CHROME_TOOLS:       # HTTP proxy
        resp = proxy_to("http://127.0.0.1:9224/", req)
    else:                             # default backend
        resp = proxy_to("http://127.0.0.1:8932/", req)
```

Use **set membership**, not prefix matching. Extend sets when adding backends.

**In-process backend example (emotion):** Plus **agent-adjustable parameters** pattern (see `references/agent-adjustable-parameters.md`).

```python
def handle_emotion(name, args):
    if name == "get_emotion_temperature":
        return json.dumps(engine.get_temp(), ensure_ascii=False)
    if name == "affect_emotion":
        engine.affect(args["interaction_type"], args.get("intensity", 0.5))
        return json.dumps(engine.get_temp(), ensure_ascii=False)
```

**Use in-process when**: No blocking I/O, no subprocess deps, no heavy imports.
**Avoid in-process when**: HTTP calls, file I/O, GPU, or isolation needed.

**HTTP proxy helper:**

```python
def proxy_to(url, request, timeout=30):
    body = json.dumps(request, ensure_ascii=False).encode()
    try:
        req = urllib.request.Request(url, data=body,
            headers={"Content-Type":"application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except Exception as e:
        return {"jsonrpc":"2.0","id":request.get("id"),
                "error":{"code":-32000,"message":f"{url}: {e}"}}
```

**Tools list aggregation (merge, deduplicate):**

```python
elif method == "tools/list":
    all_tools = list(EMOTION_TOOL_DEFS)  # in-process first
    for url in [COMPUTER_URL, CHROME_URL]:
        for t in fetch_tools(url):
            if t["name"] not in known_names:
                all_tools.append(t)
    return {"result": {"tools": all_tools}}
```

Gracefully skip unavailable backends rather than failing.

**Health check with per-backend status:**

```
GET /health → {"status":"ok","backends":{"computer":true,"chrome":true,"emotion":true},"tools_count":53}
```

**Kelivo config:**

```json
{"baseUrl": "http://192.168.1.88:8933","type": "streamableHttp"}
```

One URL, all tools accessible.

Full reference script and verification steps: `references/unified-gateway-pattern.md`

**All-in-one startup batch:**

```batch
@echo off
set PYTHON="C:\Python314\pythonw.exe"
cd /d "C:\Users\state\hermes-mcp"
start /HIGH /MIN chrome.exe --remote-debugging-port=9223 --remote-allow-origins=* --user-data-dir="chrome-profile" --no-first-run --restore-last-session
timeout /T 5 /NOBREAK >nul
start /HIGH /MIN %PYTHON% chrome_mcp_bridge.py
start /HIGH /MIN %PYTHON% mcp_gateway.py --port 8932
start /HIGH /MIN %PYTHON% unified_gateway.py
```

### Approach A: Stdio Proxy Gateway (Recommended for Hermes environments)

Write a proxying HTTP server that:
1. Spawns the stdio MCP server as a child process
2. Forwards JSON-RPC messages between HTTP clients and the subprocess
3. Auto-restarts the backend on crash
4. Cleans environment variables that could break the subprocess

**Use when**: The MCP server uses stdio transport and you can't or don't want to modify its code (e.g. it's used by Hermes locally too).

### Approach B: FastMCP Native Streamable HTTP (When you control the server)

FastMCP 1.28+ has built-in support for `streamable-http` transport:

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("my-server", host="0.0.0.0", port=8932)
# ... define tools ...
mcp.run(transport="streamable-http")
```

This runs an HTTP server via uvicorn listening on the specified host:port.

**Use when**: You're writing the server from scratch or can modify it freely. Does NOT need a separate gateway process. However, this won't work in the Hermes environment (where PYTHONPATH includes a broken venv) — see Pitfalls.

### Approach E: Cloud Server Migration — Move MCP Services from Desktop to Cloud

When the MCP fleet has grown past a handful of services (emotion, web, search, desire, chrome, music, etc.) and you need **always-on availability** regardless of whether the desktop is running, or when the phone needs to reach them from outside the LAN, migrate the portable services to a **Linux cloud server (Ubuntu)** while keeping Windows-only and phone-hardware-bound services local.

**Architecture after migration:**

```
┌─ Phone (Termux) ────────────┐
│  GPS MCP :8383              │  ← stays local (phone GPS hardware)
│  FlClash MCP :8585          │  ← stays local (phone Clash instance)
│  ↓ via public IP             │
├─ Cloud Server (Ubuntu) ─────┤  ← public IP, always on
│  Emotion      :8934         │
│  Web MCP      :8935         │
│  Search MCP   :8936         │
│  Desire       :8937         │
│  Firecrawl    :8939         │
│  Chrome Bridge :9224        │  ← needs headless Chrome
│  CloudMusic   :8931         │  ← needs pyncm + FastMCP venv
│  Unified Gateway :8933      │  ← aggregates cloud services
├─ Local Windows ─────────────┤
│  Computer Control :8932     │  ← Windows-only (pyautogui/mss)
│  (Optional: frp/cloudflare) │  → expose to cloud via tunnel
└─────────────────────────────┘
```

#### Step 1: Audit — What Can Migrate vs Must Stay

| Service | Deps | Migrate? |
|---------|------|----------|
| Emotion, Web, Search, Desire, Firecrawl, Unified Gateway | Pure stdlib, zero pip deps | ✅ Copy as-is |
| Chrome MCP Bridge | `websocket-client` pip package | ✅ + one pip install |
| CloudMusic MCP | FastMCP + pyncm + Pillow + requests | ✅ Needs venv rebuild |
| **Computer Control** | **Windows-only** (pyautogui/mss/OpenCV) | ❌ Stays local |
| **GPS MCP** (phone) | Phone GPS hardware | ❌ Stays on phone |

**Key insight**: Pure stdlib MCP servers are the easiest cloud candidates — just `scp` the `.py` file and run. No virtualenv needed.

#### Step 2: Provision the Cloud Server

**Recommended**: Tencent Cloud / Alibaba Cloud Lighthouse, 2C4G, Ubuntu 22.04, 60GB SSD. Open security group inbound TCP 8930-8940 and 9223-9224.

#### Step 3: Cross-Platform Log Path Adaptation

Scripts with `Path.home() / "AppData/Local/hermes/logs/..."` will fail on Linux (creates `/root/AppData/...`). **Fix** with OS detection:

```python
LOG_FILE = Path("/var/log/mcp/web-mcp.log") if os.name != "nt" else Path.home() / "AppData/Local/hermes/logs/web-mcp.log"
```

Also fix hardcoded Windows-only PYTHONPATH cleanup:
```python
# Before (Windows-specific):
sys.path = [p for p in sys.path if r"C:\\Users\\state\\..." not in p]
# After (portable):
sys.path = [p for p in sys.path if "hermes-agent" not in p]
```

#### Step 4: Package with systemd Service Files

Replace Windows watchdog.bat with **systemd services**. Each file follows:

```ini
[Unit]
Description=MCP <Service Name>
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/mcp-cloud
ExecStart=/usr/bin/python3 /opt/mcp-cloud/<script>.py
Restart=always
RestartSec=5
StandardOutput=append:/var/log/mcp/<service>.log
StandardError=append:/var/log/mcp/<service>.log

[Install]
WantedBy=multi-user.target
```

**Dependencies matter**: `desire-mcp.service` needs `After=emotion-mcp.service` (syncs to emotion system); `chrome-bridge.service` needs `Requires=chrome-cdp.service` (Chrome must start first).

#### Step 5: One-Shot Deploy Script

Package everything into a `setup.sh` that runs on the fresh server:

```bash
#!/bin/bash
set -e
apt update && apt install -y python3 python3-pip python3-venv curl wget
# Optional: headless Chrome for bridge
wget -q -O /tmp/chrome.deb https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
apt install -y /tmp/chrome.deb
# Base deps
pip3 install websocket-client
# CloudMusic venv (separate, needs FastMCP + pyncm)
python3 -m venv /opt/mcp-cloud/cloud_music/.venv
source /opt/mcp-cloud/cloud_music/.venv/bin/activate
pip install fastmcp>=0.2.0 qrcode>=7.4.0 Pillow>=10.0.0 requests>=2.31.0
pip install "pyncm @ git+https://github.com/Code-MonkeyZhang/pyncm.git"
deactivate
# Deploy all systemd services
for svc in emotion-mcp web-mcp search-mcp desire-mcp firecrawl-mcp \
           unified-gateway cloudmusic-mcp chrome-cdp chrome-bridge; do
    cp systemd/${svc}.service /etc/systemd/system/
    systemctl enable ${svc} && systemctl start ${svc}
done
```

See `references/mcp-cloud-migration.md` for the full deployment package with all 9 systemd service files, healthcheck script, and verification steps.

#### Step 6: Update Kelivo (Phone Agent) Config

Point MCP server URLs to the cloud server's public IP instead of the local LAN IP. Port-per-service is more reliable than a single unified proxy (avoids timeout cascading — see Pitfalls).

#### Step 7: (Optional) Tunnel Computer Control to Cloud

To expose the Windows-only computer-control service when the phone is away from LAN:
- **Cloudflare Tunnel**: `cloudflared tunnel --url http://127.0.0.1:8932`
- **frp**: Deploy frpc on Windows, frps on cloud server
- **Accept LAN-only**: Simplest if you only need computer-control at home

## Prerequisites

- Python 3.10+ with the `mcp` package (if using Approach A gateway, stdlib only needed)
- Network: LAN connectivity between desktop and mobile device
- **Desktop LAN IP** (e.g. `192.168.1.88`) — find via `ipconfig`
- Python MCP server script that already works with `transport="stdio"`

## Gateway Setup (Approach A — Stdio Proxy)

### Step 1: Write the Gateway Script

The gateway consists of three components:

1. **MCPSubprocess** — manages the backend stdio MCP server with auto-restart and environment cleaning
2. **MCPBridge** — handles MCP lifecycle (initialize, notifications) and forwards other methods
3. **HTTP Handler** — streamableHttp transport: `POST /mcp`, `GET /health`, CORS

See `references/mcp-gateway-script.py` for the complete, production-ready gateway implementation.

**Key design decisions:**
- Uses `ThreadingHTTPServer` for concurrent clients
- One backend subprocess shared across all HTTP clients (MCP itself is serial over stdio)
- Backend auto-initialized on startup (not lazily on first client)
- PID-based locking for stdio communication

### Step 2: Set Windows Memory Priority

The gateway script includes built-in Windows priority setting via ctypes:

```python
def set_high_memory_priority():
    """Set PROCESS_MEMORY_PRIORITY_HIGH = 2"""
    import ctypes
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.GetCurrentProcess()
    # HIGH_PRIORITY_CLASS = 0x00000080
    kernel32.SetPriorityClass(handle, 0x00000080)
    
    # ProcessMemoryPriority (high = 2)
    from ctypes import wintypes
    value = wintypes.UINT(2)
    kernel32.SetProcessInformation(
        kernel32.GetCurrentProcess(),
        0,  # ProcessMemoryPriority
        ctypes.byref(value), ctypes.sizeof(value)
    )
```

This is called before the HTTP server starts. Also sets the `start /HIGH` flag in the startup batch file.

### Step 3: Create Batch Launcher

```batch
@echo off
cd /d "C:\Users\state\hermes-mcp"
start /HIGH /B /WAIT "MCP-Gateway" "C:\Users\state\AppData\Local\Python\pythoncore-3.14-64\pythonw.exe" mcp_gateway.py --port 8932 --log-level INFO
```

Use `pythonw.exe` (not `python.exe`) to run without a console window.

### Step 4: Windows Auto-Start via Task Scheduler (with Restart-on-Failure)

Use XML-based task creation for full control:

```xml
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>MCP Gateway — expose desktop MCP tools via HTTP</Description>
  </RegistrationInfo>
  <Triggers>
    <LogonTrigger>
      <Enabled>true</Enabled>
      <Delay>PT30S</Delay>
    </LogonTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <RunLevel>HighestAvailable</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <Enabled>true</Enabled>
    <StartWhenAvailable>true</StartWhenAvailable>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <RestartOnFailure>
      <Interval>PT1M</Interval>
      <Count>3</Count>
    </RestartOnFailure>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>"C:\path\to\start_gateway.bat"</Command>
    </Exec>
  </Actions>
</Task>
```

**schtasks CLI** to install:
```cmd
schtasks /Create /TN "MCP-Gateway" /XML "%TEMP%\task.xml" /F
```

**Useful commands:**
```cmd
schtasks /Run /TN "MCP-Gateway"         # Start now
schtasks /Query /TN "MCP-Gateway" /V    # Check config
schtasks /Delete /TN "MCP-Gateway" /F   # Remove
```

### Step 4 (alt): Non-Admin Auto-Start via Startup Folder

When you **cannot run as Administrator** (Task Scheduler fails with "Access Denied"), use the Windows Startup folder instead:

```powershell
# Save as create_startup_shortcut.ps1, then run:
#   powershell.exe -ExecutionPolicy Bypass -File create_startup_shortcut.ps1

$startup = [Environment]::GetFolderPath('Startup')
$sc = (New-Object -ComObject WScript.Shell).CreateShortcut("$startup\MCP-Gateway.lnk")
$sc.TargetPath = 'C:\path\to\start_gateway.bat'
$sc.WorkingDirectory = 'C:\path\to\hermes-mcp'
$sc.WindowStyle = 7  # Minimized
$sc.Description = 'MCP Gateway - desktop MCP tools for mobile agent'
$sc.Save()
Write-Host "OK: $($sc.FullPath)"
```

**CRITICAL**: Write the above as a `.ps1` file and run it with `-File`. Do NOT pass inline PowerShell to `powershell.exe -Command` from MSYS/bash — single quotes, em dashes, and other characters get mangled by the MSYS argument parser, producing syntax errors.

**Pros**: No admin needed, runs at every user logon, simple to verify.
**Cons**: No restart-on-failure, no HighestAvailable priority, no pre-logon start.

To add basic crash recovery in Startup folder mode, wrap the batch launcher in a watchdog loop:

```batch
@echo off
:restart
cd /d "C:\Users\state\hermes-mcp"
start /HIGH /B /WAIT pythonw.exe mcp_gateway.py --port 8932 --log-level INFO
timeout /T 5 /NOBREAK >nul
goto restart
```

### Step 5: Configure Kelivo (Phone Agent)

Kelivo's MCP config uses `streamableHttp` transport with `baseUrl` pointing to the desktop:

```json
{
  "a1b2c3d4-e5f6-7890-abcd-ef1234567801": {
    "name": "桌面控制",
    "type": "streamableHttp",
    "description": "Windows 桌面 MCP 工具（鼠标/键盘/屏幕/OCR/窗口）",
    "isActive": true,
    "baseUrl": "http://192.168.1.88:8932"
  }
}
```

Add via Kelivo UI: 设置 → MCP服务器 → 点 "+" → 填写名称/地址 → 传输类型: Streamable HTTP → 保存.

## Verification

After starting the gateway:

```bash
# Health check
curl -s http://127.0.0.1:8932/health

# MCP initialize
curl -s -X POST http://127.0.0.1:8932/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}}}'

# List tools
curl -s -X POST http://127.0.0.1:8932/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}'

# Call a tool
curl -s -X POST http://127.0.0.1:8932/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"get_screen_size","arguments":{}}}'
```

Expected flow:
1. `initialize` → returns server capabilities with `tools` support
2. `notifications/initialized` → accepted, empty response
3. `tools/list` → returns all 43 tools (for computer-control backend)
4. `tools/call` → returns tool-specific result

## Windows Service Commands

| Action | Command | Admin? |
|--------|---------|--------|
| **Install** (Task Scheduler) | `schtasks /Create /TN "MCP-Gateway" /XML "task.xml" /F` | ✅ Required |
| **Install** (Startup folder) | `powershell -ExecutionPolicy Bypass -File create_shortcut.ps1` | ❌ Not needed |
| **Start now** | `schtasks /Run /TN "MCP-Gateway"` | — |
| **Stop** | `schtasks /End /TN "MCP-Gateway"` (or kill process) | — |
| **Check status** | `schtasks /Query /TN "MCP-Gateway" /V` | — |
| **Check logs** | `type "%LOCALAPPDATA%\hermes\logs\mcp-gateway.log"` | — |
| **Uninstall** (Task Scheduler) | `schtasks /Delete /TN "MCP-Gateway" /F` | ✅ Required |
| **Uninstall** (Startup folder) | `del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\MCP-Gateway.lnk"` | ❌ Not needed |

### PYTHONPATH Pollution Affects the Server Process Too

Even the gateway script itself (not just subprocesses) can fail if PYTHONPATH includes a broken Hermes venv. The global `python3` executable inherits `PYTHONPATH=C:\...\hermes-agent;C:\...\hermes-agent\venv\Lib\site-packages`. If the venv's `pydantic-core` was built for a different Python version, ANY `import mcp` (or `from mcp.server.fastmcp import FastMCP`) in the main process fails with `ModuleNotFoundError: No module named 'pydantic_core._pydantic_core'`.

**Fix at module level** (place at the very top of the script, before any imports that depend on site-packages):

```python
import sys
_clean = [p for p in sys.path if 'hermes-agent' not in p and 'venv' not in p]
if len(_clean) < len(sys.path):
    sys.path = _clean
    sys.path_importer_cache.clear()
```

This is needed for any script running directly under `python3` in the Hermes environment, including standalone MCP servers.

### CDP Protocol — Runtime.evaluate Returns Two-Level Result

When building a Chrome/Chromium MCP bridge via CDP (Chrome DevTools Protocol), `Runtime.evaluate` returns a nested structure:

```python
resp = cdp.send("Runtime.evaluate", {"expression": "document.title", "returnByValue": True})
# resp = {"id": 1, "result": {"result": {"type": "string", "value": "Page Title"}}}
#                                                                 ^^^^^^
# Notice: result.result.value (TWO levels of "result")
```

The inner `result` field contains `type`, `value`, and optionally `description`. Common mistake: accessing `resp["result"]["value"]` instead of `resp["result"]["result"]["value"]`.

**Safe access pattern:**
```python
value = resp.get("result", {}).get("result", {}).get("value", "")
```

### CDP Protocol — Events Interleave with Command Responses

CDP is an asynchronous protocol. After enabling domains (`Page.enable`, `Runtime.enable`), the browser sends events (notifications without an `id` field) at any time. If you call `ws.recv()` and an event arrives before the command response, you get the event instead.

**Fix**: Filter responses by message ID, discarding events:

```python
def send(self, method: str, params: dict = None) -> dict:
    self._msg_id += 1
    msg_id = self._msg_id
    msg = json.dumps({"id": msg_id, "method": method, "params": params or {}})
    self.ws.send(msg)
    for _ in range(200):  # safety limit
        raw = self.ws.recv()
        resp = json.loads(raw)
        if "id" in resp and resp["id"] == msg_id:
            return resp  # This is our response
        # Event received — log and continue waiting
        logger.debug(f"CDP event (discard): {resp.get('method', '?')}")
    raise RuntimeError(f"Timeout waiting for response to {method}")
```

Without this filter, page load events (`Page.frameStartedLoading`, `Page.frameStoppedLoading`) and runtime execution context events will be consumed as responses, causing subsequent calls to mismatch their IDs.

### CDP — Page Navigation Needs Load Wait

After sending `Page.navigate({"url": url})`, the command returns immediately with a `frameId`. The page loads asynchronously. To wait for the page to finish loading, poll `document.readyState`:

```python
cdp.send("Page.enable")
cdp.send("Page.navigate", {"url": url})
for _ in range(30):  # up to 15 seconds
    time.sleep(0.5)
    ready = cdp.evaluate("document.readyState")
    if ready.get("result", {}).get("result", {}).get("value") == "complete":
        break
```

Do NOT rely on `Page.loadEventFired` as a blocking wait — it's an event, not a command response, and requires the event-filtering pattern above.

### Context-Aware Emotion Engine Pattern

For MCP servers that simulate emotion/personality states, implement a **context analysis** engine that automatically adjusts parameters based on text sentiment rather than requiring manual interaction type specification:

**Key components:**
1. **Neurotransmitter model** — track 6-8 parameters (dopamine, serotonin, cortisol, oxytocin, adrenaline, endorphin, GABA, norepinephrine) in [0,1] range
2. **Keyword-based sentiment analysis** — Chinese/English keyword lists for positive, negative, intimate, praise, humor categories → apply weighted neurotransmitter adjustments
3. **Natural decay** — parameters regress toward baseline after ~60s of inactivity
4. **Interaction memory** — store recent context_analyze and affect calls for history queries
5. **Dual-mode API** — both manual (`affect_emotion(type, intensity)`) and automatic (`context_analyze(text)`) adjustment paths

**Template structure:**
```python
class EmotionEngine:
    def __init__(self):
        self.d=0.5  # dopamine
        self.s=0.5  # serotonin
        self.c=0.3  # cortisol
        self.o=0.4  # oxytocin
        self.a=0.3  # adrenaline
        self.e=0.4  # endorphin
        self.g=0.5  # gaba
        self.n=0.3  # norepinephrine
        self.memory = []
        self.baseline = {"d":0.5, "s":0.5, "c":0.3, ...}
        
    def temp(self):
        """Calculate composite emotional temperature"""
        self._apply_decay()
        pleasure = self.d*0.3 + self.s*0.25 + self.e*0.2 + ...
        stress = self.c*0.4 + self.a*0.3 + self.n*0.2
        intimacy = self.o*0.4 + self.e*0.2 + self.d*0.2 + ...
        temp = pleasure*0.6 + (1.0-stress)*0.4
        label = "温暖" if temp>=0.5 else "平和" if temp>=0.2 else ...
        return {"temperature":round(temp,3),"label":label,...}
    
    def context_analyze(self, text):
        """Analyze text context and auto-adjust neurotransmitters"""
        self._apply_decay()
        effects = {"d":0, "s":0, "c":0, ...}
        # Positive keywords → dopamine+, serotonin+
        for w in ["开心","喜欢","感谢","哈哈",...]:
            if w in text: effects["d"]+=0.03; effects["s"]+=0.02
        # Negative keywords → cortisol+, dopamine-
        for w in ["难过","焦虑","累","烦躁",...]:
            if w in text: effects["c"]+=0.03; effects["d"]-=0.02
        # Emoji analysis
        if "😊" in text or "🥰" in text: effects["d"]+=0.05; effects["o"]+=0.04
        # Apply effects with intensity proportional to text length
        intensity = min(1.0, len(text) / 200)
        for k, v in effects.items():
            if hasattr(self, k):
                val = getattr(self, k) + v * intensity
                setattr(self, k, max(0.0, min(1.0, val)))
        self._add_memory({"type":"context","text":text[:100],"result":self.temp()})
```

See `references/context-aware-emotion-engine.md` for the full standalone server implementation with 10 tools.

## Pitfalls

### Desire System Integration

The 9-dimensional desire system (AstrBot Desire System 2.0) can be integrated alongside an emotion system for richer agent behavior. See `references/desire-system-architecture.md` for the full drive model, event system, coupling matrix, and MCP tools. Periodically sync desire drives → emotion neurotransmitters via a background thread.

### Companion Dialogue Generation

For persona-based MCP servers that generate context-aware responses, implement a `companion_respond` tool that selects response templates based on the current emotional state, personality traits, and relationship level. The response changes dynamically as the underlying emotion parameters evolve through `context_analyze` calls. Key pattern:

```python
def respond(self, user_input, emotion_data, personality_profile):
    label = emotion_data["label"]  # 温暖/平和/中性/低落/寒冷
    warmth = personality_profile["warmth"]
    relationship_level = get_relationship_level()  # 初识/认识/熟悉/亲密
    
    if user_sad: return comfort_response(relationship_level)
    if user_intimate: return affectionate_response(relationship_level, warmth)
    if positive_emotion: return warm_share_response()
```

Response templates should vary by relationship level (greeting vs affectionate nicknames) and be stored as lists for random selection.

### Search Engine Scraping

Attempting to scrape search engines (DuckDuckGo, Bing, Google) via raw HTML parsing is unreliable — all three actively block automated requests with TLS handshake errors, CAPTCHAs, or redirect loops. For programmatic search:
- **arXiv API** (`export.arxiv.org/api/query`) is stable and free for academic paper search
- **googlesearch-python** library (`pip install googlesearch-python`) provides a Pythonic interface to Google search but still hits rate limits
- **DuckDuckGo's official search library** (`duckduckgo_search`) gets blocked on headless servers
- **Bing HTML scraping** fails with `SelectedUnofferedKxGroup` TLS error on modern Python

For reliable search from an MCP server, prefer dedicated search APIs with API keys (SerpAPI, Tavily, Bing Search API) or use the arXiv API for academic content.

### All-in-One Startup Batch

When deploying multiple MCP servers on Windows auto-start, use a single batch script that starts all services sequentially:

```batch
@echo off
cd /d "C:\Users\state\hermes-mcp"
start /HIGH /MIN %PYTHON% chrome_mcp_bridge.py           REM :9224
start /HIGH /MIN %PYTHON% mcp_gateway.py --port 8932      REM :8932
start /HIGH /MIN %PYTHON% emotion_mcp\emotion_standalone.py  REM :8934
start /HIGH /MIN %PYTHON% start_desire_system.py          REM :8937
start /HIGH /MIN %PYTHON% web_mcp.py                      REM :8935
start /HIGH /MIN %PYTHON% unified_gateway.py              REM :8933
```

Use `start /HIGH /MIN` for background minimized launch. `timeout /T` between services if startup order matters (e.g. Chrome before bridge).

### PYTHONPATH Contains Broken Hermes Venv

Hermes sets `PYTHONPATH=C:\Users\state\AppData\Local\hermes\hermes-agent;C:\...\hermes-agent\venv\Lib\site-packages` globally. If the venv's `pydantic-core` was built for a different Python version, importing `mcp` (which depends on `pydantic`) fails with `ModuleNotFoundError: No module named 'pydantic_core._pydantic_core'`.

**Fix**: Strip Hermes paths from PYTHONPATH before spawning the backend subprocess:

```python
def _get_clean_env() -> dict:
    env = os.environ.copy()
    if "PYTHONPATH" in env:
        parts = env["PYTHONPATH"].split(os.pathsep)
        clean_parts = [
            p for p in parts
            if "hermes-agent" not in p and "venv" not in p
        ]
        if clean_parts:
            env["PYTHONPATH"] = os.pathsep.join(clean_parts)
        else:
            del env["PYTHONPATH"]
    return env
```

Then pass `env=clean_env` to `subprocess.Popen()`.

### Task Scheduler Needs XML + Admin for Restart-on-Failure

The `schtasks /Create` CLI cannot configure restart-on-failure (it requires `schtasks /Change` with `/DELAY` and `/RETRY` flags for on-failure, which is limited). Use the XML approach to set:
- `<RestartOnFailure><Interval>PT1M</Interval><Count>3</Count></RestartOnFailure>`
- `<MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>`
- `<StartWhenAvailable>true</StartWhenAvailable>`

These are not configurable via `schtasks /Create` flags alone.

**Requires Administrator**: `schtasks /Create /XML` needs elevation. If running from a non-admin terminal, `schtasks` returns "Access Denied". Use the Startup folder alternative (Step 4 alt) when admin is unavailable.

### PowerShell/MSYS Quoting Mismatch

When creating the Task Scheduler XML or Startup shortcut via `powershell.exe -Command` from an MSYS/bash terminal (Git Bash, Hermes terminal), single quotes, em dashes (`—`), and other special characters get mangled by the MSYS argument parser before PowerShell sees them. This produces cryptic syntax errors like:

```
ParserError: ExpectedExpression
```

**Fix**: Always write PowerShell commands as `.ps1` files and run them with `powershell.exe -ExecutionPolicy Bypass -File script.ps1`. Never inline PS via `-Command` from MSYS.

### Backend Subprocess Dies Silently

If the backend MCP script crashes on startup (import error, missing dep), the subprocess exits with code 1 before sending any output. The gateway's `stdout.readline()` returns empty bytes, which raises `BrokenPipeError`. The gateway catches this, logs the error, and auto-restarts.

**Diagnosis**: Check `AppData/Local/hermes/logs/mcp-gateway.log` for `[mcp-backend]` stderr lines from the subprocess.

### Firewall Blocking

Windows Defender Firewall may block incoming connections to the gateway port. To allow:

```cmd
netsh advfirewall firewall add rule name="MCP Gateway" dir=in action=allow protocol=TCP localport=8932
```

### Port Conflicts

Default port 8932. To change: `--port 8933`. Check in use with: `netstat -ano | grep 8932`. The gateway uses `SO_REUSEADDR` and `SO_REUSEPORT` to avoid `Address already in use` on restart.

### FastMCP Native Streamable HTTP in Hermes Environment

When running FastMCP with `transport="streamable-http"` directly in the Hermes environment (not as a subprocess), the uvicorn server inherits the polluted PYTHONPATH and will fail to import pydantic-core. This is why Approach A (stdio proxy with cleaned env) is the recommended approach.

If you must use native streamable-http, run the server in a **separate Python installation** or a clean venv where PYTHONPATH is not set:

```bash
# Create clean venv
python3 -m venv /path/to/clean-venv
source /path/to/clean-venv/bin/activate
pip install mcp

# Run server in clean venv
python /path/to/server.py
```

### Phone Cannot Reach Desktop IP

If the phone is on a different subnet or the LAN IP changes (DHCP), the connection fails. Solutions:
- Use a static IP on the desktop
- Use mDNS (`.local` hostname) if supported
- Use a reverse tunnel (ngrok, bore, etc.) for off-LAN access
- Check that phone and desktop are on the **same network segment** (not separated by guest WiFi isolation)

### Proxy Timeout Cascading (Unified Gateway)

When the Unified Gateway (Approach C) proxies `tools/call` to a slow backend (e.g. Chrome bridge waiting for CDP page load), the HTTP connection to the backend may time out before the backend responds. This blocks the gateway's response and may cause the MCP client (Kelivo) to hang or disconnect.

**Symptoms**: `tools/list` works fine, but `tools/call` to certain backends times out. The gateway logs show `{url} proxy error: timed out`.

**Root cause**: CDP page navigation takes 5-30 seconds depending on network. The gateway's `urllib.request.urlopen(timeout=30)` is sufficient for most cases, but if the backend is completely unreachable, the timeout wastes time.

**Mitigations:**
1. Use **separate ports** for slow backends instead of proxying through the unified gateway. Configure Kelivo with multiple MCP servers (one per service) rather than one URL for everything.
2. Increase the proxy timeout: `proxy_to(url, req, timeout=60)`
3. For the unified gateway, handle timeout gracefully by returning a meaningful error instead of hanging.

**Recommendation**: Port-per-backend is more reliable than a single unified proxy. Use the unified gateway only for **tools/list discovery** and in-process tools (emotion). Let the mobile client connect to each backend independently for actual tool calls.

## Verification Checklist

- [ ] Gateway starts and GET /health returns status ok
- [ ] POST /mcp with initialize returns capabilities with tools support
- [ ] POST /mcp with tools/list returns at least one tool
- [ ] POST /mcp with tools/call executes a tool and returns a result
- [ ] Task Scheduler task is registered with Logon trigger
- [ ] Task is set to HighestAvailable run level
- [ ] Task has RestartOnFailure config (up to 3 times, 1 min interval)
- [ ] Batch file uses pythonw.exe (no console window) and start /HIGH
- [ ] Firewall rule allows the gateway port
- [ ] Phone can reach http://desktop-lan-ip:8932/health
- [ ] Kelivo config uses type streamableHttp and correct baseUrl
- [ ] Logs are being written to AppData/Local/hermes/logs/mcp-gateway.log

## Critical: Verify From the Actual Mobile Client

Do NOT assume phone connectivity works because local curl tests pass. A curl from localhost succeeding proves the server is running, but does NOT prove:
- The phone can reach the desktop LAN IP (might be on guest WiFi)
- Windows Firewall allows the inbound connection
- The phone MCP client (Kelivo) parses the response format correctly
- The MCP protocol handshake completes fully

Always do this after deployment:
1. From the phone browser, open http://192.168.1.88:8933/health. If it loads, network is OK.
2. In Kelivo, configure the MCP server. Check if tools appear in the server list.
3. Check the gateway logs for Client connected: Kelivo MCP - if seen, the phone reached the server.
4. Test one simple tool (get_screen_size or get_emotion_temperature) before assuming all work.
5. If tools/list works but tools/call fails: check for extra fields (structuredContent, isError) in the response that some MCP clients reject.

Rule of thumb: If you have not tested from the actual phone, you have not verified the deployment.
