---
name: custom-mcp-authoring
description: "Author, test, and register custom MCP servers with Hermes Agent — Python FastMCP servers for desktop automation, API integration, or any custom tooling"
version: 1.5.0
author: Vivica
tags: [mcp, hermes, server, custom, python, fastmcp, tooling, android]
---
metadata:
  hermes:
    tags: [mcp, hermes, server, custom, python, fastmcp, tooling, android, phone, termux, kelivo]
    related_skills: [hermes-agent-skill-authoring]
---

# Custom MCP Server Authoring

Write and deploy custom MCP servers that expose tools directly inside Hermes Agent conversations.

## When to Use

- You need a tool that doesn't exist in Hermes' built-in toolset
- You want to control local hardware (mouse, keyboard, screen, windows) from within an agent session
- You have a Python library that should be available as a first-class agent tool
- You want to wrap an internal API or CLI as structured tool calls

## Prerequisites

```bash
# MCP Python SDK
python3 -m pip install mcp

# For stdio transport servers (most common)
# No extra deps — Hermes launches the server as a subprocess
```

## Server Architecture

A custom MCP server is a Python script using FastMCP that:

1. Defines tools via `@mcp.tool()` decorators
2. Runs with `mcp.run(transport="stdio")` for Hermes integration
3. Communicates JSON-RPC over stdin/stdout

### Minimal Template

```python
#!/usr/bin/env python3
from mcp.server import FastMCP

mcp = FastMCP("my-server",
    instructions="What this server does",
    dependencies=("pkg1", "pkg2"))

@mcp.tool()
def hello(name: str) -> str:
    """Say hello to someone

    Args:
        name: The person to greet
    """
    return f"Hello, {name}!"

if __name__ == "__main__":
    mcp.run(transport="stdio")
```

## Step-by-Step Workflow

### 1. Write the Server Script

- Place it under `~/AppData/Local/hermes/mcp-servers/` (recommended)
- Use `@mcp.tool()` with proper docstrings — these become the tool description in Hermes
- Return JSON strings from tool functions for structured data
- Type hints on parameters become the schema that Hermes uses for argument validation

### 2. Test Locally First

```bash
# Send initialize + tools/list via stdin
printf '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}}}\n{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}\n' | python3 /path/to/server.py
```

### 3. Register with Hermes

```bash
hermes mcp add <server-name> --command python3 --args /path/to/server.py
```

This saves to `config.yaml`. Tools are auto-discovered on next startup.

**Pitfall**: The server must respond to `initialize` within the connect_timeout (default 60s). If it hangs on imports or fails, `hermes mcp add` will report "Connection closed". Fix: test locally first.

### 4. Use in Conversations

After restarting Hermes or using `/reload-mcp`:

```
mcp_{server_name}_{tool_name}
```

Example: `mcp_my_server_hello` (hyphens in server name become underscores).

## Tool Calling Semantics

- Tools are called synchronously from the agent's perspective
- The agent sends JSON-RPC `tools/call` with tool name + arguments
- The server's return value (a string) becomes the tool result
- Wrap structured data in `json.dumps()` for parseable responses

## Tool Naming Convention

```
mcp_{server_name}_{tool_name}
```

- Hyphens and dots in server/tool names → underscores
- Server `computer-control`, tool `mouse_move` → `mcp_computer_control_mouse_move`

## Reference: Computer-Control MCP Server

A full worked example of a 25-tool MCP server for Windows desktop automation (mouse, keyboard, screen capture, window management) is documented in:

`references/computer-control-pattern.md`

This includes the complete tool inventory, the screenshot+vision feedback loop technique for GUI automation, clipboard handling for Unicode input, coordinate mapping formulas, and known pitfalls.

## MCP Gateway/Proxy Pattern (Stdio → HTTP)

When you have an **existing stdio-based MCP server** (like `computer-control.py`) and want to expose it to **remote MCP clients** (phone agents, other machines), use a proxy gateway that bridges stdio ↔ streamableHttp.

### Architecture

```
Phone Agent (Kelivo)           Gateway (:8932)               Backend MCP
     │                              │                              │
     │  POST /  (JSON-RPC)          │                              │
     │─────────────────────────────▶│   stdin/stdout (JSON-RPC)    │
     │                              │─────────────────────────────▶│
     │                              │◀─────────────────────────────│
     │◀─────────────────────────────│                              │
```

### When to Use

- The MCP server only supports `transport="stdio"` and you need HTTP
- You want one MCP server shared across multiple clients
- The server's Python env conflicts with Hermes' venv (PYTHONPATH isolation)
- You need process isolation + auto-restart on crash

### Key Implementation Details

**1. PYTHONPATH cleanup** — Hermes injects its venv into `PYTHONPATH`, which may have broken pydantic-core for your Python version. Strip it before spawning the backend:

```python
env = os.environ.copy()
if "PYTHONPATH" in env:
    parts = env["PYTHONPATH"].split(os.pathsep)
    clean = [p for p in parts if "hermes-agent" not in p and "venv" not in p]
    if clean: env["PYTHONPATH"] = os.pathsep.join(clean)
    else: del env["PYTHONPATH"]
```

**2. StreamableHttp endpoint** — Kelivo POSTs to **root `/`**, not `/mcp`. Accept both:

```python
def do_POST(self):
    path = urlparse(self.path).path or "/"
    if path in ("/", "/mcp"):  # handle MCP request
```

**3. Auto-restart** — On empty stdout read, the backend crashed. Restart and retry:

```python
line = proc.stdout.readline()
if not line:  # Backend died
    self._restart()
    line = proc.stdout.readline()
```

**4. Thread safety** — Use `threading.Lock` around the stdio read/write since the HTTP server is threaded.

### Kelivo Config

```json
{
  "type": "streamableHttp",
  "baseUrl": "http://192.168.1.88:8932"
}
```

Do NOT append `/mcp` to `baseUrl` — Kelivo POSTs to the root path.

### Windows Auto-Start (No Admin)

Create a Startup folder shortcut:

```powershell
$ws = New-Object -ComObject WScript.Shell
$sc = $ws.CreateShortcut([Environment]::GetFolderPath('Startup') + '\MCP-Gateway.lnk')
$sc.TargetPath = 'C:\path\to\start_gateway.bat'
$sc.WorkingDirectory = 'C:\path\to\hermes-mcp'
$sc.WindowStyle = 7; $sc.Save()
```

Where `start_gateway.bat` uses `pythonw.exe` and `/HIGH` priority:

```batch
start /HIGH /B /WAIT "C:\Python314\pythonw.exe" mcp_gateway.py --port 8932
```

For crash recovery, use Task Scheduler (admin) with XML containing `<RestartOnFailure>` + `<RunLevel>HighestAvailable</RunLevel>`.

### Full Reference

A complete worked example of the gateway + all startup scripts + Task Scheduler XML is at:

`references/mcp-gateway-pattern.md`

## Unified Gateway Pattern (Multi-Backend Aggregation)

When you have **multiple MCP backends** (computer-control, Chrome bridge, emotion engine) and want to expose them all through a **single URL**, use a unified gateway that routes by tool name prefix.

### Architecture

```
Client (Kelivo)
     │  POST /  (all tools on one URL)
     ▼
┌─────────────────────────────────────┐
│  Unified Gateway                    │
│  ┌─────────────────────────────────┐│
│  │ emotion_*       → in-process   ││
│  │ chrome_*        → HTTP :9224   ││
│  │ (all others)    → HTTP :8932   ││
│  └─────────────────────────────────┘│
└─────────────────────────────────────┘
```

### When to Use

- You have multiple MCP servers and want ONE URL for the phone agent
- You're adding in-process tools alongside external backends
- You want to combine tools from different sources transparently

### Implementation (HTTP Proxy + In-Process)

```python
# Tool name → backend mapping
EMOTION_NAMES = {"get_emotion_temperature", "affect_emotion", "express_feeling",
                 "get_personality_profile", "get_emotion_insight",
                 "set_personality_trait", "observe_user_input", "get_emotion_history"}
CHROME_NAMES = {"chrome_navigate", "chrome_get_web_content"}

def do_POST(self):
    method = req.get("method", "")
    if method == "initialize":
        respond_with_merged_capabilities()
    elif method == "tools/list":
        # Fetch from ALL backends, combine, deduplicate
        all_tools = list(BUILTIN_TOOLS)
        all_tools += fetch_tools("http://127.0.0.1:8932/")   # Computer-control
        all_tools += fetch_tools("http://127.0.0.1:9224/")   # Chrome bridge
        respond({"tools": all_tools})
    elif method == "tools/call":
        name = params["name"]
        if name in EMOTION_NAMES:
            result = handle_emotion(name, args)         # In-process
        elif name in CHROME_NAMES:
            result = proxy_to("http://127.0.0.1:9224/") # HTTP proxy
        else:
            result = proxy_to("http://127.0.0.1:8932/") # HTTP proxy
```

#### PYTHONPATH Fix for Standalone Scripts

When a standalone MCP server script (not a subprocess) fails to import libraries that are installed system-wide but shadowed by the Hermes venv, add a sys.path cleanup at the very top of the file:

```python
import sys
_clean = [p for p in sys.path if 'hermes-agent' not in p and 'venv' not in p]
if len(_clean) < len(sys.path):
    sys.path = _clean
    sys.path_importer_cache.clear()
```

This must come BEFORE any third-party imports. The Hermes runtime sets `PYTHONPATH` to include its agent venv, which may have broken/incompatible packages (e.g. `pydantic-core` built for Python 3.11 that crashes on Python 3.14).

#### Key Design Decisions

1. **Builtin tools (in-process)** — Lightweight Python objects (emotion/personality engines) embedded directly. No subprocess overhead.
2. **HTTP proxy for external backends** — Forward JSON-RPC via `urllib`, return response unchanged. No need to manage stdio subprocesses.
3. **Tool name prefix routing** — `chrome_*` → Chrome bridge, `emotion_*` → emotion. Everything else → computer-control. Simple and predictable.
4. **Live tools/list** — Each `tools/list` call propagates to all backends. No restart needed when tools change.
5. **Unified health endpoint** — `GET /health` returns `{backends: {computer, chrome, emotion}}` showing reachability.

### Kelivo Config

```json
{
  "baseUrl": "http://192.168.1.88:8933",
  "type": "streamableHttp"
}
```

### Files

A complete worked example combining emotion + computer-control + Chrome bridge at:

`references/unified-gateway-pattern.md`

## Reference: Phone Deployment Patterns

Detailed reference for deploying MCP servers on Android phones via Termux for Kelivo or other mobile AI agents is in:

`references/phone-deployment-patterns.md`

This includes Kelivo architecture (VIVICA_SOUL.md, skills/, MANIFEST.json), the Kelivo skill file format for `/sdcard/kelivo/skills/`, known MCP implementations (GPS Location, Emotion Temperature, FlClash Control, Huawei Health, android-remote-control), MCP config format for Kelivo, and common pitfalls for Android phone deployment (ADB install blocking, Termux battery optimization, GPS timeout, memory constraints).

## CDP (Chrome DevTools Protocol) Bridge Pattern

Connect to a running Chrome/Chromium instance via CDP to expose web browsing as MCP tools (`chrome_navigate`, `chrome_get_web_content`).

### Architecture

```
MCP Client → HTTP :9224 → CDP Bridge (Python) → WebSocket :9223 → Chrome
```

### Chrome Launch (Windows)

Start Chrome with isolated profile:

```
chrome.exe --remote-debugging-port=9223 --remote-allow-origins=* --user-data-dir="C:\path\to\chrome-profile" --no-first-run --restore-last-session
```

Key flags: `--remote-allow-origins=*` is **required** (otherwise WS returns 403).

### CDPClient — Async Event Handling (Critical)

```python
class CDPClient:
    def send(self, method, params=None):
        self._msg_id += 1
        msg_id = self._msg_id
        self.ws.send(json.dumps({"id": msg_id, "method": method, "params": params or {}}))
        for _ in range(200):
            raw = self.ws.recv()
            resp = json.loads(raw)
            if "id" in resp and resp["id"] == msg_id:
                return resp
            # Discard async events (Page.frameStartedLoading, etc.)
        raise RuntimeError(f"CDP timeout for {method}")
```

**Why**: CDP sends async events (notifications without IDs) between responses. Without filtering by ID, `ws.recv()` picks up events instead of command responses, desynchronizing subsequent calls.

### Runtime.evaluate Response Structure

Response is **nested two levels** — always access via `result.result.value`:

```python
resp = cdp.evaluate("document.title")
# resp = {"id": 3, "result": {
#   "result": {"type": "string", "value": "Hacker News"}
# }}
title = resp.get("result", {}).get("result", {}).get("value", "")
```

### Single-Connection Navigate+Extract

Navigate and extract content on the **same** WebSocket connection:

```python
cdp = CDPClient(ws_url)
cdp.send("Page.enable")
cdp.send("Runtime.enable")
cdp.send("Page.navigate", {"url": url})
# Poll until ready
for _ in range(60):
    ready = cdp.evaluate("document.readyState")
    if ready.get("result", {}).get("result", {}).get("value", "") == "complete": break
    time.sleep(0.5)
# Extract content
meta = cdp.evaluate("JSON.stringify({title: document.title, url: location.href})")
content = cdp.evaluate("document.body?.innerText || ''")
cdp.close()
```

### Verify CDP

```bash
curl -s http://127.0.0.1:9223/json | python3 -m json.tool
```

Returns array of page tabs, each with `webSocketDebuggerUrl`.

### Full Reference

A complete Chrome MCP Bridge Python script is at:

`references/chrome-cdp-bridge-pattern.md`

### Full Reference: Desire System

A complete desire/drive system for AI companions (9-dimension drive matrix, thought pool, coupling, SQLite persistence) is at:

`references/astrbot-desire-system-pattern.md`

Integrates with the Companion Responder via a background sync thread that maps desire drives → emotion neurotransmitters.

## Running with Streamable HTTP Transport

FastMCP 1.28+ natively supports `streamable-http` transport (no separate gateway needed):

```python
mcp = FastMCP("my-server", host="0.0.0.0", port=8932)
mcp.run(transport="streamable-http")  # Starts uvicorn HTTP server
```

The `host` and `port` parameters control where the HTTP server listens. Default: `127.0.0.1:8000`.

**Caveat in Hermes environment**: If `PYTHONPATH` includes a broken Hermes venv (broken pydantic-core), the uvicorn server will fail to import pydantic. Use a clean venv or the stdio proxy gateway pattern (see [MCP Gateway/Proxy Pattern](#mcp-gatewayproxy-pattern-stdio--http) above).

**Use when**: You control the server code, want a standalone HTTP endpoint, and don't need to share the server with Hermes's local stdio consumer.

## Companion Responder Pattern (Emotion + Relationship)

For MCP servers that generate context-aware emotional responses with relationship tracking (virtual companion / human-machine relationship use cases).

### Architecture

```
User text → context_analyze() → adjust neurotransmitters → update relationship → companion_respond()
                                                                                      ↓
                                                                           Personalized reply + emotion state
```

### Context Analysis (Keyword → Neurotransmitter)

Map user input keywords to neurotransmitter deltas. Pure rule-based, zero API calls:

```python
def context_analyze(self, text):
    effects = {\"dopamine\": 0.0, \"serotonin\": 0.0, \"cortisol\": 0.0, \"oxytocin\": 0.0}
    
    # Positive words → dopamine ↑, serotonin ↑
    for w in [\"开心\",\"喜欢\",\"感谢\",\"幸福\",\"哈哈\"]:
        if w in text: effects[\"dopamine\"] += 0.03; effects[\"serotonin\"] += 0.02
    
    # Negative words → cortisol ↑, dopamine ↓
    for w in [\"难过\",\"焦虑\",\"累\",\"孤独\",\"哭\"]:
        if w in text: effects[\"cortisol\"] += 0.03; effects[\"dopamine\"] -= 0.02
    
    # Intimate words → oxytocin ↑
    for w in [\"想你\",\"抱抱\",\"亲爱的\",\"宝贝\",\"在一起\"]:
        if w in text: effects[\"oxytocin\"] += 0.05; effects[\"dopamine\"] += 0.03
    
    # Emoji detection
    if \"🥰\" in text or \"❤️\" in text: effects[\"dopamine\"] += 0.05
    
    # Apply with intensity proportional to text length
    intensity = min(1.0, len(text) / 200)
    for k, v in effects.items():
        setattr(self, k, max(0.0, min(1.0, getattr(self, k) + v * intensity)))
```

Word lists are organized by emotional category (positive/negative/intimate/praise/humor) with emoji support.

### Natural Decay

Emotions naturally decay toward baseline when no interaction occurs for >60s:

```python
def _decay(self):
    elapsed = time.time() - self.last_update
    if elapsed > 60:
        steps = min(int(elapsed / 60), 10)
        for _ in range(steps):
            for attr, baseline in self.baseline.items():
                val = getattr(self, attr)
                if val > baseline: setattr(self, attr, max(baseline, val - DECAY_RATE))
                elif val < baseline: setattr(self, attr, min(baseline, val + DECAY_RATE))
    self.last_update = now
```

### Relationship Level System

Track relationship progression based on interaction count and intimacy:

```python
def get_relationship_level(self):
    intimacy = self.oxytocin * 0.4 + self.dopamine * 0.2 + self.endorphin * 0.2 + self.gaba * 0.2
    count = min(len(self.history) / 50, 1.0)   # 50 interactions = full
    level = intimacy * 0.6 + count * 0.4
    if level >= 0.8: return \"亲密\", level
    if level >= 0.5: return \"熟悉\", level
    if level >= 0.2: return \"认识\", level
    return \"初识\", level
```

### Template-Based Response Generation

Generate responses based on emotional state + user input classification + relationship level:

```python
def respond(self, user_input, emotion_data, personality_profile):
    rel_name, rel_score = get_relationship_level()
    
    # Title changes with relationship
    if rel_score >= 0.8: title = random.choice([\"亲爱的\",\"宝贝\"])
    elif rel_score >= 0.5: title = \"小可爱\"
    else: title = \""
    
    # Classify user mood
    user_negative = any(w in user_input for w in [\"累\",\"难过\",\"焦虑\",\"哭\"])
    user_intimate = any(w in user_input for w in [\"想你\",\"抱抱\",\"爱\"])
    
    # Route to template group
    if user_intimate:
        replies = [f\"{title}～我也想你呀(´▽`)ʃ♡\", \"想一直陪着你\"]
    elif user_negative:
        replies = [f\"{title}别难过，我在这里陪着你\", \"一切都会好起来的\"]
    else:
        # Route by current emotion label
        replies = emotion_label_replies[emotion_data[\"label\"]]
    
    return random.choice(replies)
```

This runs entirely locally with no API calls.

### Tool Design

```python
TOOLS.append({\"name\":\"context_analyze\", ...
              \"name\":\"companion_respond\", ...
              \"name\":\"observe_and_respond\", ...  # Combined: analyze + respond in one call
              \"name\":\"get_relationship_status\", ...})
```

**`observe_and_respond`** is the one-stop tool for mobile agents: analyze user text → update emotions → generate response → return everything in one MCP call.

### Pitfalls

- **Inline curl with Chinese chars fails** via MSYS/bash. Always use `-d @file.json` with UTF-8 encoded JSON files.
- **Natural decay can feel like "losing progress"** — make decay rate low (0.02 per minute) and cap max steps to 10.
- **Relationship level is session-only** unless persisted to disk. Consider SQLite for cross-session persistence.
- **Template responses get repetitive** — add at least 3-4 variants per mood state and use `random.choice()`.

## Web Fetch / Scrape Patterns

### MCP Server Pattern

Simple HTTP MCP server for fetching web pages, extracting content, and analyzing text. Pure stdlib.

**Alternative: Firecrawl-compatible REST API.** If you already use `firecrawl-py` SDK or `firecrawl` CLI (or want to), a standalone FastAPI server implementing the Firecrawl v2 protocol (POST /v2/scrape, /v2/search, /v2/map) is lighter than an MCP server for mobile agents — no MCP protocol overhead, SDK/CLI compatible out of the box. See `references/firecrawl-pattern.md` for the FastAPI REST-API version, and `references/firecrawl-local-pattern.md` for a pure Python MCP server version (no FastAPI/uvicorn needed).

### Core Tools

- `fetch_url(url, extract_text)` — GET a URL, return HTML or extracted text
- `extract_content(url)` — Fetch + strip tags/nav/ads, return clean text
- `extract_links(url)` — Fetch + extract all `<a href>` links with text
- `analyze_text(text)` — Character/word count, keyword frequency (Chinese + English stop words)
- `batch_fetch(urls, max_pages)` — Fetch up to N pages in sequence

### Content Extraction

```python
from bs4 import BeautifulSoup  # pip install beautifulsoup4

def html_to_text(html, max_len=50000):
    soup = BeautifulSoup(html, 'html.parser')
    for tag in soup(['script','style','nav','footer','header','aside','noscript']):
        tag.decompose()
    text = soup.get_text(separator='\n')
    return '\n'.join(l.strip() for l in text.split('\n') if l.strip())[:max_len]
```

Fallback when BeautifulSoup unavailable: `re.sub(r'<[^>]+>', ' ', html)`.

### Serving Pattern

```python
class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get(\"Content-Length\", 0)))
        req = json.loads(body.decode(\"utf-8\"))
        method, rid = req.get(\"method\"), req.get(\"id\")
        
        if method == \"initialize\":
            respond(capabilities + serverInfo)
        elif method == \"tools/list\":
            respond(tools=list_of_tool_definitions)
        elif method == \"tools/call\":
            result = execute_tool(params[\"name\"], params[\"arguments\"])
            respond(result={\"content\": [{\"type\": \"text\", \"text\": result}]})
```

### Pitfall: `text()` method on DDGS returns list, not iterator

When using `duckduckgo_search`:
```python
# WRONG — hangs/timeouts
for r in DDGS().text(query): ...

# RIGHT — force list
results = list(DDGS().text(query))
```

Search engine HTML scraping is unreliable — DDG/Bing/Google all block automated requests. **arXiv API is free and stable**: `http://export.arxiv.org/api/query?search_query=all:{query}&max_results=8`.

## Windows Firewall for MCP Services

When MCP servers listen on `0.0.0.0` (all interfaces), Windows Defender Firewall may block inbound connections from the LAN.

### Check if Blocked

```powershell
# From another machine on LAN
Test-NetConnection -ComputerName 192.168.1.88 -Port 8932
```

### Add Inbound Rule (Admin Required)

```powershell
New-NetFirewallRule -DisplayName "MCP-Gateway-8932" -Direction Inbound `
    -Protocol TCP -LocalPort 8932 -Action Allow -Profile Any
```

### Default Behavior

Windows **allows** inbound connections on **Private** networks without explicit rules. If the phone fails to connect:
1. Verify both devices are on the same network subnet (192.168.1.x)
2. Check phone WiFi is not on Guest/Isolated mode
3. Temporarily disable Windows Defender Firewall to test: if it works, add an explicit allow rule

### Service Reliability (24/7 Watchdog)

For production MCP deployments, use a watchdog that checks all services every 60s via HTTP health endpoints and restarts any that fail:

```python
SERVICES = [
    {"name": "Gateway", "port": 8932, "url": "http://127.0.0.1:8932/health",
     "cmd": [PYTHON, "mcp_gateway.py", "--port", "8932"], "delay": 6},
]
def check(url, timeout=3):
    try: urllib.request.urlopen(url, timeout=timeout); return True
    except: return False
while True:
    time.sleep(60)
    for svc in SERVICES:
        if not check(svc["url"]):
            subprocess.Popen(svc["cmd"], cwd=BASE)
```

### Hermes TUI process exit notifications

When MCP servers are started via `terminal(background=true)`, old process exit notifications (`[IMPORTANT: Background process proc_xxx terminated]`) appear for processes that were killed previously (e.g. during upgrades). These are **stale notifications** — they do not affect currently running processes. Verify actual service state via port health checks rather than relying on background process status.

### `pythonw.exe` for Background Daemons

On Windows, `python.exe` opens a console window when run as a background daemon. Use `pythonw.exe` to suppress the console window:

```batch
start "Name" /REALTIME /MIN "C:\path\to\pythonw.exe" server.py --port 8932
```

This is essential for user-facing startup scripts that run on login (Startup folder). The user should not see 8 terminal windows pop up.

**Pythonw.exe path**:
```
C:\Users\state\AppData\Local\Python\pythoncore-3.14-64\pythonw.exe
```

For uv venvs, use:
```
cd project-dir\.venv\Scripts\pythonw.exe
```

### Chrome Crash on CDP Port```

Chrome needs `--disable-gpu` to prevent `exit_code=34` crashes. Startup order: Chrome → Bridge → Gateway → others.

## uv Venv for Dependency Isolation

When an MCP server needs conflicting deps (pyncm fork, Pillow, fastmcp v3), use uv to create an isolated env:

```bash
uv venv && uv pip install -e .
```

Then bridge via subprocess with clean env:

```python
proc = subprocess.Popen([".venv/Scripts/python.exe", "server.py"])
```

Use uv venv for servers with C extensions (pyncm, Pillow). Use PYTHONPATH cleanup for pure-Python servers.

## Pitfalls

### PYTHONPATH Isolation (Critical in Hermes env)

Hermes sets `PYTHONPATH` to the agent's dir and venv:
```
PYTHONPATH=C:\...\hermes-agent;C:\...\hermes-agent\venv\Lib\site-packages
```

The Hermes venv may contain `pydantic-core` built for Python 3.11, incompatible with system Python 3.14. When MCP subprocesses import `mcp → pydantic → pydantic-core`, Python finds the broken binary first:

```
ModuleNotFoundError: No module named 'pydantic_core._pydantic_core'
```

**Fix**: Strip Hermes paths before spawning subprocesses:
```python
env = os.environ.copy()
if "PYTHONPATH" in env:
    parts = env["PYTHONPATH"].split(os.pathsep)
    clean = [p for p in parts if "hermes-agent" not in p and "venv" not in p]
    if clean: env["PYTHONPATH"] = os.pathsep.join(clean)
    else: del env["PYTHONPATH"]
```

**Verify** the subprocess can import mcp cleanly:
```bash
python3 -c "from mcp.server.fastmcp import FastMCP; print('OK')"
```

If `mcp` isn't installed system-wide: `python3 -m pip install mcp`

### npx on Windows — `npx.cmd` not `npx`

When spawning Node.js MCP packages via `subprocess.Popen` on Windows, use the full path to `npx.cmd` — the bare `npx` binary doesn't work as a subprocess:

```python
def find_npx():
    for p in os.environ.get("PATH","").split(os.pathsep):
        for name in ("npx.cmd","npx"):
            if os.path.isfile(os.path.join(p,name)): return os.path.join(p,name)
    for prefix in [r"C:\Program Files\nodejs", r"C:\Program Files (x86)\nodejs"]:
        for name in ("npx.cmd","npx"):
            if os.path.isfile(os.path.join(prefix,name)): return os.path.join(prefix,name)
    return "npx.cmd"
```

Without this, `subprocess.Popen(["npx", ...])` raises `FileNotFoundError` because MSYS/bash provides a `npx` shell script but Python's `CreateProcess` needs `.cmd`.

### Chinese Characters in curl via MSYS/bash

When testing MCP servers with inline JSON containing Chinese text, MSYS/bash mangles the encoding:

```bash
# WRONG — Chinese chars get mangled
curl -d '{"text":"你好"}' http://127.0.0.1:8934/
# RIGHT — write JSON to file first
echo '{"text":"你好"}' > req.json
curl -d @req.json http://127.0.0.1:8934/
```

Always use `-d @file.json` for CJK test payloads.

### REALTIME Priority on Windows Startup

For persistent MCP daemons, use the highest priority class:

```batch
start "Name" /REALTIME /MIN pythonw.exe server.py --port 8932
```

`/REALTIME` = `REALTIME_PRIORITY_CLASS`. Use `pythonw.exe` (no console) for background daemons.

### FastMCP v3 `streamable-http` Incompatible with Kelivo

FastMCP v3.x (standalone `fastmcp` PyPI package) implements `streamable-http` transport differently from the `mcp` SDK. It requires:

1. **Session ID** — Each connection gets a unique session. POSTs without a session header return `"Bad Request: Missing session ID"`.
2. **Accept header** — `Accept: application/json, text/event-stream` must be sent.
3. **Path** — Endpoint is `/mcp` not `/`.

Kelivo sends POST to its configured `baseUrl` with no session management. This means **FastMCP v3's streamable-http cannot be used directly with Kelivo**.

**Fix**: Instead of using FastMCP v3, write a pure-stdlib MCP server using `http.server.ThreadingHTTPServer` that handles JSON-RPC manually (same pattern as the Web Fetch / Emotion / Firecrawl servers in this suite). The stdlib servers accept POST on `/` without session headers and work with Kelivo out of the box.

**Detect which FastMCP**:
```python
import fastmcp; print(fastmcp.__version__)  # v3.x = standalone package
from mcp.server import FastMCP             # SDK package
```

### FastMCP API Version Mismatch

Different `mcp` package versions have different FastMCP constructors:

```python
# v1.28+ (current)
mcp = FastMCP("name",
    instructions="Description",
    dependencies=("pkg",))

# Older versions might use 'description' instead of 'instructions'
# Check with: python3 -c "import inspect; from mcp.server import FastMCP; print(inspect.signature(FastMCP.__init__))"
```

### Dependencies Not on Hermes-Venv Python

Hermes' internal venv (`~/AppData/Local/hermes/hermes-agent/venv/`) may not have your server's dependencies. Either:

- Install deps in the system Python that runs the server: `python3 -m pip install <deps>`
- Or use `--command` pointing to the correct Python interpreter

### Environment Isolation

MCP stdio subprocesses get a **filtered environment** (safe vars only: PATH, HOME, USER, etc.). Explicitly pass needed env vars:

```yaml
# In config.yaml mcp_servers section
mcp_servers:
  my-server:
    command: "python3"
    args: ["/path/to/server.py"]
    env:
      MY_API_KEY: "sk-..."
```

### Server Doesn't Re-connect Mid-Session

MCP servers connect at Hermes startup. To add/reload while running:
```bash
hermes mcp add <name> --command python3 --args /path.py
# Then inside the agent session:
/reload-mcp
```

If `/reload-mcp` doesn't bring tools in (tools are snapshotted mid-session), restart the session with `/reset`.

### Termux Remote Control via ADB

When deploying to Android Termux and the phone screen is visible, commands can be typed programmatically:
```bash
adb shell input text "command"
adb shell input keyevent 66   # Enter
```
**Gotchas**: `input text` does not handle spaces. Use `adb shell input keyevent 62` (Space) as a separate call. Commands are case-sensitive — `pkg update` works, `pkgupdate` does not. Chinese keyboards intercept `/` when typed after `~`, garbling paths like `~/hermes-mcp` into `//hermes-mcp`. Workaround: use full absolute paths (`/data/data/com.termux/files/home/...`) or write a script to `/sdcard/` and run via `sh /sdcard/script.sh`. See `references/phone-deployment-patterns.md` for the complete keyevent reference table and Python helper.

### pip install mcp Fails on Termux (Rust/pydantic-core)

`pip install mcp` fails in Termux with `pydantic-core` build errors because it requires Rust compilation (`maturin`). Fix: write MCP servers using ONLY Python stdlib (`http.server`, `json`, `socketserver.ThreadingMixIn`). This is zero-dependency and works on any platform. See `references/phone-deployment-patterns.md` for the complete template.

### Naming Collision: Method Overrides Same-Name Attribute

When a class has both attribute and method with the same name (e.g. `self.a = 0.3` + `def a(self)`), Python method definitions **override** the attribute. Any code reading `self.a` as a float gets the bound method, triggering `TypeError: unsupported operand type(s) for *: 'method' and 'float'`.

Fix: never reuse a name for both attribute and method. Rename methods descriptively.

### BrokenPipeError: Client Disconnects Before Response

Kelivo may close the connection before the response body is fully sent, raising `BrokenPipeError: [Errno 32] Broken pipe` at `self.wfile.write()`. Fix: wrap write() in try/except and silently pass.

### Kelivo Tool Activation: System Prompt Is Key

On mobile agents (Kelivo), listing tools via `tools/list` is NOT enough. The AI needs **explicit instructions** in its system prompt (`VIVICA_SOUL.md`) about which tools exist, when to call each (trigger patterns), and what arguments to pass. Edit `/sdcard/kelivo/VIVICA_SOUL.md` to add a tool usage guide section with per-tool triggers and argument values. Without this, the mobile AI sees tools but never calls them.

### Kelivo SSE Connection Refused/Timeout

When deploying MCP servers for Kelivo on Android:
1. Use `type: "sse"` in Kelivo config, NOT `"streamableHttp"` — the latter fails with local servers on ColorOS
2. Server MUST use `ThreadingMixIn` in the HTTPServer — single-threaded servers block on the SSE keepalive loop and can't accept subsequent POST requests
3. Use LAN IP (e.g. `192.168.1.170`) instead of `127.0.0.1` in `baseUrl` — ColorOS blocks cross-app localhost connections
4. JSON-RPC notifications (`id: null`) should return HTTP 202 with empty body, not a JSON-RPC response

### Phone-Only MCP Config Storage

Kelivo stores MCP server configs in its **internal** app data (`/data/data/com.psyche.kelivo/`), not in the `/sdcard/kelivo/` file tree. Without root you cannot write the MCP config file directly. The user must add servers through Kelivo's UI (Settings → MCP → Add Server). What you CAN do from ADB:

- Write skill files to `/sdcard/kelivo/skills/*.md` to teach the agent about MCP tools
- Register new skills in `/sdcard/kelivo/SKILLS_INDEX.json`
- Update `/sdcard/kelivo/VIVICA_SOUL.md` to give the agent MCP awareness (add a capability entry)

## MCP Architecture Patterns

These patterns emerged from building a suite of phone-deployed MCP servers. They apply to any MCP server, not just phone targets.

### LoverConnect Pattern (Raw Socket — Zero Dependencies)

For MCP servers that must run in **Termux** (where `pip install mcp` fails with pydantic-core/Rust compilation errors), use the raw socket pattern directly from [LoverConnect](https://github.com/LoverConnect/LoverConnect)'s `ServerSocket` implementation:

```python
import json, socket, threading

s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("0.0.0.0", port)); s.listen(5)

def handle(body):
    if not body: return INIT_RESPONSE  # Empty body = Kelivo's liveness check
    msg = json.loads(body)
    method = msg.get("method", "")
    if method == "tools/list": return {"tools": [...]}
    if method == "tools/call": return {"content": [{"type": "text", "text": "..."}]}

while True:
    c, _ = s.accept()
    threading.Thread(target=handle_client, args=(c,), daemon=True).start()
```

**Key differences from FastMCP:**
- Socket NOT path-routed — any POST at any path triggers `handle()`
- Empty body returns initialize — Kelivo sends this as a liveness discovery check
- Thread per connection — no async, no event loop
- Response is raw HTTP — not SSE, not WebSocket
- Zero dependencies — pure stdlib, works on any Python 3.x

### Dual-Backend Pattern

The server supports multiple data sources selected by environment variables, falling back gracefully:

```python
class DataBackend:
    def get_heart_rate(self, date=None): raise NotImplementedError

class GadgetbridgeBackend(DataBackend): ...   # Local SQLite
class HuaweiCloudBackend(DataBackend): ...     # REST API
class MockBackend(DataBackend): ...             # Test data

def get_backend():
    if os.environ.get("GB_DB"): return GadgetbridgeBackend(...)
    if os.environ.get("HUAWEI_CLIENT_ID"): return HuaweiCloudBackend(...)
    return MockBackend()
```

**Benefits**: Test with mock data in development, switch to real data in production via env vars; agent can introspect which backend is active via a `get_backend_info` tool.

### Runtime-Configurable Engine Parameters (Agent-Adjustable)

For MCP engines whose behavior should be tunable by the calling agent (emotion thresholds, keyword weights, decay rates, etc.), expose ALL internal parameters via dedicated get/set tool pairs:

```python
# Expose current config
TOOLS.append({"name": "get_config", "description": "Read all configurable parameters",
    "inputSchema": {"type":"object","properties":{}}})

# Individual mutation tools
TOOLS.append({"name": "set_weight", "description": "Adjust calculation weight",
    "inputSchema": {"type":"object","properties":{
        "weight_name": {"type":"string"},
        "value": {"type":"number"}
    }, "required": ["weight_name","value"]}})

TOOLS.append({"name": "set_threshold", "description": "Adjust label temperature thresholds",
    "inputSchema": {"type":"object","properties":{
        "label": {"type":"string"},
        "min_temperature": {"type":"number"}
    }, "required": ["label","min_temperature"]}})

TOOLS.append({"name": "set_decay", "description": "Adjust decay rate/interval/multiplier",
    "inputSchema": {"type":"object","properties":{
        "param": {"type":"string"},
        "value": {"type":"number"}
    }, "required": ["param","value"]}})

TOOLS.append({"name": "add_keyword", "description": "Add keyword to emotional category",
    "inputSchema": {"type":"object","properties":{
        "category": {"type":"string"},
        "word": {"type":"string"}
    }, "required": ["category","word"]}})

TOOLS.append({"name": "get_memory", "description": "Read interaction history with filtering",
    "inputSchema": {"type":"object","properties":{
        "filter_type": {"type":"string", "enum":["affect","context","all"]},
        "limit": {"type":"number", "default":50}
    }}})
```

**Architecture**: Store parameters in a `self.config` dict or as instance attributes. Each get/set tool operates on the live object — no restart required. The `get_config` tool returns everything the agent needs to make informed adjustments.

**Why expose**: The agent (Kelivo) reads conversation context and memory via `get_memory`, then adjusts parameters via `set_*` to tune behavior — e.g. increasing dopamine weight when the user is responsive, lowering decay during active conversation.

**Implementation**: Store config in a runtime dict so calling agent can read the full schema:
```python
def get_config(self):
    return {
        "weights": self.weights,          # dict of named multipliers
        "thresholds": self.label_thresholds,  # [[label, min], ...]
        "word_effects": self.word_effects,    # {category: {nt: delta}}
        "decay": {"rate": self.decay_rate, "interval": self.decay_interval, "max_steps": ...},
        "baseline": self.baseline,
        "current_state": self.get_neurotransmitters(),
    }
```

**Pitfall**: Not every parameter should be mutable — protect critical invariants (e.g. sum of weight = 1.0 is enforced, thresholds maintain ordering). Validate in the setter.

### Stateful Engine Pattern

For servers that maintain internal state (emotion, personality, conversation history):

```python
class EmotionEngine:
    def __init__(self):
        self.neurotransmitters = { "dopamine": 0.5, "serotonin": 0.5, ... }
        self.history = []
    
    def update(self):   # Called every tool invocation
        # Natural decay toward equilibrium
        for nt in self.neurotransmitters.values():
            nt.decay()
    
    def affect(self, triggers: dict):
        self.update()
        for name, delta in triggers.items():
            self.neurotransmitters[name] += delta
```

**Tool design**: Provide one "mutate" tool (e.g. `affect_emotion`) and one "observe" tool (e.g. `get_emotion_temperature`). The agent calls mutate first, then observe to see the effect.

### Dynamic Personality Engine Pattern

For MCP servers that adapt their behavior to the user (emotion, personality, communication style matching):

```python
class PersonalityEngine:
    """Learns user traits from interactions rather than using preset profiles."""
    
    def __init__(self):
        self.inferred_user_profile = {
            "communication": {"directness": 0.5, "technical_language": 0.5},
            "thinking_style": {"analytical": 0.5, "systematic": 0.5},
            "emotional_needs": {"understanding_over_fix": 0.5},
        }
        self.interaction_count = 0
        self._update_personality()
    
    def _update_personality(self):
        p = self.inferred_user_profile["communication"]
        self.directness = p["directness"] * 0.9
        self.warmth = max(0.4, min(0.8, 1.0 - (p["directness"] * 0.3)))
    
    def observe_interaction(self, msg=""):
        self.interaction_count += 1
        if "直接" in msg:
            self.inferred_user_profile["communication"]["directness"] = min(1.0, ...)
        self._update_personality()
    
    def get_profile(self) -> dict:
        return {
            "type": "dynamic_learned_personality",
            "interactions_analyzed": self.interaction_count,
            "current_traits": {"directness": round(self.directness, 3), "warmth": round(self.warmth, 3)},
            "learning_status": "active" if self.interaction_count > 0 else "initial",
            "note": "Personality learns from interactions, not preset templates"
        }
```

**Key design decisions**: Separate `inferred_user_profile` (what we know about user) from `current_traits` (how AI adapts). Every tool call with user input calls `observe_interaction()`. Seed initial profile from USER_PROFILE.json, MEMORY.json, or chat history analysis for a good starting point.

### External API Integration Pattern

For servers that talk to HTTP APIs (Clash, Huawei Health Kit, OpenStreetMap):

```python
class ClashAPI:
    def __init__(self, api_url="http://127.0.0.1:9090", secret=""):
        self.api_url = api_url
    
    def _request(self, method, path, data=None):
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return json.loads(resp.read())
        except urllib.error.URLError as e:
            return {"error": f"Connection failed: {e.reason}", "status": "unreachable"}
```

**Key decisions**:
- Use `urllib` (stdlib) not `httpx`/`requests` to keep dependencies zero
- Return error dicts on failure, never raise — the agent can interpret error JSON
- Timeout short (3-5s) so the agent doesn't hang waiting for dead services
- Include a `health_check` / `get_backend_info` tool so the agent can verify connectivity

### Blocked-Resource List Pattern

For proxy control MCPs, maintain a curated list of known-blocked resources:

```python
BLOCKED_SITES = {
    "搜索引擎": ["google.com", "youtube.com", ...],
    "AI与科技": ["openai.com", "github.com", ...],
    ...
}

def is_blocked(domain: str) -> dict:
    # Check domain + subdomain + wildcard (google.*)
    return {"is_blocked_in_china": bool(matches), "categories": [...]}
```

**Benefits**: Agent doesn't need to remember blocked sites; single `check_site` call handles it. The list becomes a durable asset the agent can search, query, and use for auto-routing.

## Verification Checklist

- [ ] Server starts and responds to `tools/list` when tested standalone
- [ ] All tools have docstrings (these are the descriptions Hermes shows)
- [ ] Parameter names are descriptive and have type hints
- [ ] Return values are JSON-serializable strings
- [ ] Server script doesn't contain sensitive API keys (use `env` config)
- [ ] Tested with `hermes mcp test <name>` after registration
