---
name: android-mcp-server
description: "Deploy, configure, and run MCP servers on Android devices via Termux and ADB — for phone-side AI agents (Kelivo, etc.) to consume"
version: 1.2.0
author: Vivica
tags: [android, mcp, termux, adb, mobile, agent, wearable, health]
related_skills:
  - custom-mcp-authoring
---

# Android MCP Server Deployment

Deploy MCP servers **on Android phones** so phone-side AI agents (Kelivo, Claude Mobile, etc.) can consume them locally — without depending on a desktop machine on the same LAN.

## When to Use

- You need an MCP server running on the phone itself (not forwarded from desktop)
- Integrating wearable/health data (Huawei Fit, Mi Band, etc.) with a phone agent
- The phone-side agent (Kelivo, etc.) supports MCP and needs local tools
- You want to expose phone-local resources (sensors, databases, health data) as MCP tools

## Architecture

```
┌──────────────────────────────────────┐
│  Android Phone                        │
│                                       │
│  ┌──────────┐    ┌─────────────────┐  │
│  │ Kelivo   │◄──►│ MCP Server      │  │
│  │ (Agent)  │MCP │ (Termux/Python)  │  │
│  └──────────┘    └────────┬────────┘  │
│                           │           │
│  ┌────────────────────────▼────────┐  │
│  │ Data Backend                    │  │
│  │  • Gadgetbridge SQLite DB       │  │
│  │  • Huawei Health Kit Cloud API  │  │
│  │  • Android Health Connect       │  │
│  └─────────────────────────────────┘  │
└──────────────────────────────────────┘

**Bridging to Desktop MCP**: Kelivo can also connect to MCP servers running
on a desktop machine via LAN. See the `mcp-remote-access` skill for setting
up a gateway that exposes desktop MCP tools (computer-control, etc.) to
phone agents over HTTP streamableHttp transport.
```

**MCP Transport**: Use `stdio` (Kelivo spawns the server process) or `HTTP` (Kelivo connects via localhost or LAN). For **phone-local** servers, stdio is preferred. For **desktop** servers, use the `mcp-remote-access` gateway pattern with `streamableHttp` transport.

## Prerequisites

- Android phone (no root required)
- USB debugging enabled (for ADB setup)
- [Termux](https://github.com/termux/termux-app) installed (from F-Droid or GitHub releases)
- Python 3.11+ in Termux (`pkg install python`)

## Step-by-Step Workflow

### 1. Install Termux on the Phone

**Via Google Play**: Not available (Termux removed from Play Store). Use **F-Droid** or **GitHub releases**.

**Via ADB** (headless, when USB connected):

```bash
# Download the arm64-v8a debug APK from GitHub releases
# https://github.com/termux/termux-app/releases

# Push to phone
adb push termux.apk /data/local/tmp/termux.apk

# Install via session-based API (works when regular adb install blocks):
adb shell pm install-create -r -t -S <apk_size_bytes>
# → Returns: Success: created install session [SESSION_ID]
adb shell pm install-write -S <apk_size_bytes> <SESSION_ID> termux.apk /data/local/tmp/termux.apk
adb shell pm install-commit <SESSION_ID>
```

**Pitfall**: On ColorOS/OxygenOS (OnePlus) and some other OEM ROMs, `adb install` or `pm install` may time out because the system shows a confirmation dialog. The session-based API (`pm install-create/write/commit`) bypasses this.

**Pitfall**: Pushing to `/sdcard/` and running `pm install` from there fails with "System server has no access to read file context". Always use `/data/local/tmp/` as the staging path.

### 2. Set Up Termux Environment

Open Termux on the phone and run:

```bash
pkg update -y
pkg upgrade -y
pkg install -y python
```

**Do NOT run `pip install mcp`** — it fails on Termux with pydantic-core compilation errors (requires Rust + maturin, which aren't available). See "Python mcp Package Fails on Termux" in the Pitfalls section. All MCP servers on Termux must use Python stdlib only.

**Pitfall**: `termux-setup-storage` creates a `~/storage/shared` symlink to `/sdcard/`. Run this first if you need to access files from Termux's shared storage.

**Pitfall**: Termux doesn't auto-start on boot. For persistent MCP servers, use Termux:Boot (com.termux.boot) add-on or a foreground service via `termux-wake-lock`.

### 3. Write the MCP Server

**CRITICAL: `pip install mcp` fails on Termux** with `pydantic-core` compilation errors because it requires Rust + `maturin`, which aren't available in the Termux environment. **Do not rely on the `mcp` Python package.** Write servers using ONLY Python stdlib (`socket`, `json`, `threading`, `http.server`).

Key considerations for **phone-optimized** MCP servers:

- **Multi-backend design**: Support both local and cloud data sources
- **Mock data mode**: Include a mock backend for development/testing
- **Zero dependencies**: Use Python stdlib only — no `pip install` required
- **Raw TCP sockets**: Follow the LoverConnect pattern (raw HTTP JSON-RPC, not SSE)

**Preferred: Raw Socket Server (LoverConnect Pattern)**

This is the ONLY reliable pattern for running MCP servers on Termux for Kelivo consumption. It uses zero external dependencies and speaks plain HTTP JSON-RPC — no SSE, no pip packages.

```python
#!/usr/bin/env python3
"""MCP Server — Zero-dependency raw socket, same pattern as LoverConnect"""
import json, sys, threading, socket

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8686

def handle(body):
    """Handle JSON-RPC request. Empty body → returns initialize response."""
    if not body:  # Kelivo sends empty POST on first connect
        return {"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-03-26",
            "capabilities":{"tools":{"listChanged":False}},
            "serverInfo":{"name":"my-server","version":"1.0"}}}
    try: msg = json.loads(body)
    except: return {"jsonrpc":"2.0","id":1,"error":{"code":-32700,"message":"Parse error"}}
    i=msg.get("id",1); m=msg.get("method","")
    if m=="initialize": ...
    if m=="tools/list":
        return {"jsonrpc":"2.0","id":i,"result":{"tools":[
            {"name":"tool1","description":"...","inputSchema":{"type":"object","properties":{}}},
        ]}}
    if m=="tools/call":
        p=msg.get("params",{}); n=p.get("name",""); a=p.get("arguments",{})
        result = {"content":[{"type":"text","text":json.dumps({"ok":True},ensure_ascii=False)}]}
        return {"jsonrpc":"2.0","id":i,"result":result}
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
            rl = f.readline()  # Request line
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

**Critical: HTTP keep-alive loop for Kelivo.** Kelivo sends multiple JSON-RPC requests (initialize, tools/list, tools/call) on the same TCP connection. The template above closes after one request, causing "Transport disconnected" on subsequent requests. Fix — wrap the handler in a loop:

```python
def handle_client(c):
    try:
        f = c.makefile("rb")
        while True:  # ← keep-alive loop
            rl = f.readline()
            if not rl: break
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
                c.sendall(f"HTTP/1.1 200 OK\r\n..."
                          .encode())
        c.close()
    except: c.close()

# In main loop:
while True:
    c, a = s.accept()
    threading.Thread(target=handle_client, args=(c,), daemon=True).start()
```

**Design notes from LoverConnect source:**
- Socket bound to `0.0.0.0` (all interfaces) — not just localhost
- `makefile("rb")` with `readline()` — matches Java's `BufferedReader` pattern, much faster than byte-by-byte
- Empty body returns initialize — Kelivo sends this as a discovery/liveness check
- No path routing — handles any POST at any path identically
- Each request in its own daemon thread

**Alternative: FastMCP (for desktop/local use, NOT for Termux)**

Only use this when you can run `pip install mcp` successfully (desktop, Docker, CI):

```python
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("my-server")
@mcp.tool()
def hello(name: str) -> str:
    """Say hello"""
    return f"Hello, {name}!"
mcp.run(transport="stdio")
```

### 4. Deploy the Server to Termux

```bash
# Copy server from shared storage
cp /storage/shared/health_mcp_server.py ~/server.py
# Or via ADB from desktop:
adb push server.py /sdcard/health_mcp_server.py
# Then inside Termux:
cp /sdcard/health_mcp_server.py ~/server.py

# Run in stdio mode (for Kelivo child-process MCP):
MOCK_DATA=1 python ~/server.py

# Run in HTTP mode (for LAN/loopback):
MOCK_DATA=1 python ~/server.py --http --port 8787
# → Access at http://localhost:8787/mcp
```

**Pitfall**: Termux sessions are ephemeral. To keep the MCP server running:
```bash
# Use tmux or screen:
pkg install tmux
tmux new -s mcp -d 'MOCK_DATA=1 python ~/server.py --http --port 8787'

# Or use nohup:
nohup python ~/server.py --http --port 8787 > ~/mcp.log 2>&1 &
```

### 5. Configure Kelivo (Phone Agent) to Use the MCP Server

⚠️ **CRITICAL: Kelivo uses a different JSON format than Claude Desktop.**

Kelivo's MCP config is stored in its internal app data (`/data/data/com.psyche.kelivo/`), accessible only via the app's settings UI or JSON editor. The format uses **UUID keys** with `name`/`type`/`baseUrl` fields — NOT the `mcps`/`command`/`args` format used by Claude Desktop.

**The correct format (Kelivo JSON editor):**
```json
{
  "a1b2c3d4-e5f6-7890-abcd-ef1234567801": {
    "name": "服务器名称",
    "type": "streamableHttp",
    "description": "功能描述",
    "isActive": true,
    "baseUrl": "http://localhost:8787"
  }
}
```

| Field | Value | Note |
|-------|-------|------|
| `{uuid}` | UUID v4 | Randomly generated, unique per server |
| `name` | string | Display name in Kelivo list |
| `type` | `"streamableHttp"` | HTTP-based MCP — **NOT** `stdio` |
| `description` | string | Optional description |
| `isActive` | `true`/`false` | Enable/disable toggle |
| `baseUrl` | URL | MCP endpoint URL |

**How to add servers to Kelivo:**

The MCP config cannot be written via filesystem (no root). Do one of:

**A. Via Kelivo UI (recommended):**
```
打开 Kelivo → 设置 → MCP服务器 → 点 "+" → 填写:
  名称: 自定义名称
  传输类型: Streamable HTTP
  服务器地址: http://localhost:PORT
  是否启用: ON
→ 保存
```

**B. Via Kelivo JSON editor (bulk add):**
```
MCP服务器 → 点右上角编辑图标(✏️) → 编辑 JSON
→ 在现有配置中添加新条目（UUID格式）
→ 保存
```

**C. Via ADB tap automation (headless, if screen accessible):**
```bash
# Tap "+" button
adb shell input tap 1162 238
# Fill form fields
adb shell input tap 400 800   # Name field
# ... type name ...
adb shell input tap 400 1100  # URL field
# ... type URL ...
adb shell input tap 632 1600  # Save
```

**Pitfall — `input text` cannot type Chinese characters on Android 16:**
```java
adb shell input text "情绪温度"
// → java.lang.NullPointerException: Attempt to get length of null array
```
Use English ASCII names only with `input text`, or paste from clipboard via Termux.

**For HTTP transport (Streamable HTTP in Kelivo terms):**
- Server starts with `--http --port PORT` flag
- Kelivo connects to `http://localhost:PORT` (loopback from same device)
- Or `http://<phone-lan-ip>:PORT` (LAN access from other devices)

## MCP Conflict & Safety Checks

Before deploying a new MCP server, verify it doesn't conflict with existing ones:

```bash
# Check tool names from existing MCPs (Kelivo/common config)
# Look in Kelivo MCP config for existing server names
# Common MCPs: 高德地图 (amap), 简易搜索 (search)
# New additions: huawei-health, emotion-temperature
```

**Conflict rules:**
- MCP protocol isolates tools by server namespace: `mcp_{server_name}_{tool_name}`
- As long as server names differ (e.g., `amap`, `search`, `huawei-health`, `emotion-temperature`), tools are fully isolated
- NO conflict between: 高德地图 ↔ 简易搜索 ↔ 华为健康 ↔ 情绪温度 (different server names)
- If adding to an existing server, check tool names for uniqueness

**Safety rules:**
- MCP tools MUST NOT read/write Agent memory — all state stays in the MCP process
- MCP tools MUST NOT have side effects on other MCP configurations
- Test every new MCP with `MOCK_DATA=1` (or equivalent dry-run mode) before connecting real data

## Emotion / Personality MCP Server Pattern

A class of MCP servers that provide emotional intelligence and personality to AI agents on the phone. Useful for "人机恋" (human-AI romance) or companion-style agents.

### Architecture

```
┌────────────────────────────────────────────┐
│  Emotion MCP Server                        │
│                                            │
│  ┌──────────────────────────────┐         │
│  │ Emotion Engine               │         │
│  │  • 8 Neurotransmitter sim    │         │
│  │  • Natural decay over time   │         │
│  │  • Affect by interaction     │         │
│  │  • Emotion temperature calc  │         │
│  └──────────┬───────────────────┘         │
│             │                              │
│  ┌──────────▼───────────────────┐         │
│  │ Personality Config           │         │
│  │  • 6 traits                      │         │
│  │  • Profile generation        │         │
│  └──────────┬───────────────────┘         │
│             │                              │
│  ┌──────────▼───────────────────┐         │
│  │ MCP: 8 tools                 │         │
│  │ emotion/personality/insight  │         │
│  └──────────────────────────────┘         │
└────────────────────────────────────────────┘
```

### Neurotransmitter Engine

The emotion engine simulates 8 neurochemicals that drive emotional states:

| Neurotransmitter | Effect | Emotion Impact |
|-----------------|--------|----------------|
| Dopamine | Reward, pleasure | Joy, excitement, anticipation |
| Serotonin | Satisfaction, confidence | Contentment, pride |
| Cortisol | Stress response | Anxiety, tension |
| Oxytocin | Bonding, trust | Intimacy, attachment |
| Adrenaline | Arousal, alertness | Excitement, nervousness |
| Endorphin | Pain relief, comfort | Warmth, euphoria |
| Norepinephrine | Focus, vigilance | Concentration, alertness |
| GABA | Calming, inhibition | Relaxation, peace |

Each neurotransmitter:
- Has a value range [0.0, 1.0], starting at 0.5
- Decays naturally toward 0.5 over time (homeostasis simulation)
- Can be affected via `affect_emotion` interaction types
- Contributes to 5 composite dimensions

### Emotion Temperature

```
temperature = pleasure × 0.6 + (1.0 - stress) × 0.4
temperature range: [-1.0 (cold), +1.0 (warm)]
```

Labels (Chinese): 非常温暖❤️ / 温暖💕 / 平和😊 / 中性😐 / 低落😔 / 寒冷💔 / 冰封🖤

### Interaction Types for `affect_emotion`

| Type | Effect | Use |
|------|--------|-----|
| `affection` | oxytocin↑↑ dopamine↑↑ endorphin↑ | Expressing love (strongest) |
| `praise` | dopamine↑ serotonin↑ cortisol↓ | Complimenting |
| `care` / `comfort` | oxytocin↑ gaba↑ cortisol↓ | Soothing |
| `joke` | dopamine↑ endorphin↑ | Humor |
| `deep_talk` | oxytocin↑ serotonin↑ | Meaningful conversation |
| `missing` | oxytocin↑ dopamine↓ | Expressing missing |
| `sad` / `angry` | cortisol↑ serotonin↓ | Negative emotions |
| `ignore` | cortisol↑ dopamine↓ | Neglect (negative) |

### MCP Tools

| Tool | Purpose |
|------|---------|
| `get_emotion_temperature` | Current emotional state (neurotransmitters + composite) |
| `express_feeling` | Generate emotional text based on state |
| `affect_emotion` | Apply interaction-based emotional change |
| `get_emotion_history` | Recent emotion changes |
| `get_personality_profile` | Dynamic personality learned from user interaction (directness, analytical depth, warmth, humor, honesty) — NOT preset traits |
| `set_personality_trait` | Adjust a specific trait |
| `reset_emotion` | Reset to defaults |
| `get_emotion_insight` | Comprehensive analysis + recommended approach |
| `observe_user_input` | Learn from user text to update personality dynamically |

### Personality Engine (Dynamic Learning)

The personality system is NOT a preset template. It learns from:
- User profile data (USER_PROFILE.json)
- Memory (MEMORY.json)
- Chat history
- Live interaction via `observe_user_input`

Initial personality is derived from available user data:
- Directness: ~0.85-0.95 (inferred from communication style)
- Analytical depth: ~0.80-0.90 (inferred from thinking patterns)
- Warmth: ~0.60-0.70 (balanced to match directness)
- Humor: ~0.60-0.80 (from self-deprecating patterns)
- Honesty: ~0.95 (always truthful)

Personality updates after each `affect_emotion` or `observe_user_input` call by analyzing word choice and interaction patterns. The engine tracks user preferences (e.g., "hates flattery", "prefers system metaphors") and adjusts to match.

### Deploying Emotion MCP

The emotion MCP server must use **zero dependencies** (stdlib only). Copy the file to Termux and run directly:

```bash
# Copy server file
cp /sdcard/hermes-mcp/emotion_mcp/server.py ~/server.py

# Start on port 8686
python ~/server.py 8686 &

# Verify with curl from Termux:
curl -s --max-time 5 -X POST -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' \
  "http://127.0.0.1:8686/mcp"

# For Kelivo config (streamableHttp type):
# baseUrl: "http://<PHONE_LAN_IP>:8686/mcp"  OR  "http://127.0.0.1:8686/mcp"
```

### Emotion Server Reference File

A complete working emotion MCP server (stdlib-only, dynamic personality, keep-alive) is at:
- Desktop: `C:\\Users\\state\\hermes-mcp\\emotion_mcp\\server_final.py`
- Phone: `/sdcard/hermes-mcp/emotion_mcp/server.py`
- Runs with: `python server.py <PORT>` (no pip, no deps)
- Kelivo config: `streamableHttp` at `http://<IP>:<PORT>/mcp`

## Discovery: Finding MCP Servers with Chinese Keywords

When searching for MCP servers relevant to Chinese-language AI agents:

### GitHub Search (API)
```bash
# Chinese keyword search for emotion/personality MCPs
curl -sL "https://api.github.com/search/repositories?q=mcp+%E6%83%85%E7%BB%AA+%E4%BA%BA%E6%9C%BA%E6%81%8B&sort=stars"
curl -sL "https://api.github.com/search/repositories?q=%E6%83%85%E7%BB%AA%E6%B8%A9%E5%BA%A6+mcp+server&sort=stars"
# Broader: emotion/personality/character AI companion MCPs
curl -sL "https://api.github.com/search/repositories?q=mcp+server+emotion+personality+character&sort=stars"
```

### Xiaohongshu (小红书)
Chinese social platform with MCP deployment tutorials:
```
Search URL: https://www.xiaohongshu.com/search_result?keyword=人机恋%20MCP
Keywords to try: 人机恋 MCP, 情绪温度 MCP, AI Agent MCP, 手机Agent
```

### Notable Projects Discovered (This Session Pattern)

| Project | Stars | Description |
|---------|-------|-------------|
| `wangxijie001/yoji` | ⭐367 | AI desktop companion, 8-neurotransmitter emotion engine, MCP |
| `easlie114514/AICraft` | ⭐9 | Agent emotion frames (情绪画框), visual Skill/MCP/RAG management |
| `lhxll07/MiBandMCP` | — | Android native app: Gadgetbridge DB → MCP over LAN |
| `SabaTech-dev/huawei-health-mcp` | ⭐17 | Huawei Health Kit MCP (9 tools, FastAPI backend) |
| `nikira-studio/healthquery` | — | Health Connect → webhook → MCP dashboard |

## Local Service Control MCP Pattern (Proxy / Network)

A class of MCP servers that control **phone-local services** — starting, stopping, reconfiguring, and routing traffic through apps like FlClash (Clash-based proxy). This lets the phone-side AI agent dynamically decide which traffic needs proxying based on destination, content type, or user preference.

### Architecture: FlClash Control MCP

```
Kelivo Agent
    │
    ├─► auto_route("openai.com")
    │      │
    │      ├─► Check GFW list → BLOCKED! [AI & Tech category]
    │      └─► Clash REST API → Add rule
    │
    └─► check_site("baidu.com")
           │
           └─► GFW list → NOT FOUND → Direct OK
```

The MCP server communicates with FlClash's built-in Clash core via its REST API (localhost:9090): `MCP Server → Clash REST API (127.0.0.1:9090) → FlClash kernel → Proxy/Route`.

### Built-in GFW Site Detection

The FlClash MCP includes a curated list of commonly blocked websites. When the agent needs to access a site, it can check, auto-route if blocked, or manage rules dynamically.

**11 categories, 200+ domains:**

| Category | Examples |
|----------|----------|
| 搜索引擎 | google.com, youtube.com, googleapis.com |
| 社交网络 | facebook.com, twitter.com, instagram.com, telegram.org, discord.com |
| AI与科技 | openai.com, anthropic.com, deepseek.com, github.com, huggingface.co |
| 流媒体 | netflix.com, spotify.com, disneyplus.com, twitch.tv |
| 开发与工具 | npmjs.org, pypi.org, docker.com, flutter.dev |
| 新闻与媒体 | bbc.com, cnn.com, nytimes.com, bloomberg.com, medium.com |
| 维基与百科 | wikipedia.org, wikimedia.org |
| 地图与出行 | uber.com, airbnb.com, booking.com |
| 学术与研究 | arxiv.org, scholar.google.com, pubmed.ncbi.nlm.nih.gov |
| 支付金融 | paypal.com, stripe.com, coinbase.com |
| 其他常用 | dropbox.com, zoom.us, slack.com, figma.com |

### FlClash Control MCP Tools

| Tool | Purpose |
|------|---------|
| `check_site` | Check if a domain is in the blocked list |
| `auto_route` | **Core**: Detect + automatically add proxy rule if blocked |
| `add_proxy_rule` | Force a domain through the proxy |
| `add_direct_rule` | Force a domain to bypass the proxy |
| `search_blocked_list` | Search the curated blocked site list |
| `get_blocked_sites` | Full categorized site list |
| `get_clash_status` | Check FlClash/Clash core connectivity |
| `get_current_rules` | List custom rules added this session |
| `get_proxy_groups` | View proxy groups and node status |
| `switch_proxy_node` | Switch the active node in a proxy group |

### FlClash Configuration Optimization

**Smart Node Selection (3-Layer Strategy):**

| Layer | Type | Role | Key Parameters |
|-------|------|------|----------------|
| 🚀 智能选择 | URL-Test | Primary: auto-select fastest node | interval=180s, tolerance=50ms, lazy=true |
| ♻️ 故障转移 | Fallback | Backup: failover chain | interval=120s, final=DIRECT |
| 🌏/🌍 区域分流 | URL-Test | Optional: route by region | interval=300s |

Test URL: `http://www.gstatic.com/generate_204` (most reliable in China).

**Banking App Bypass via PROCESS-NAME Rules:**

```yaml
rules:
  - PROCESS-NAME,cmb.pb,DIRECT               # 招商银行
  - PROCESS-NAME,com.android.bankabc,DIRECT   # 农业银行
  - PROCESS-NAME,com.eg.android.AlipayGphone,DIRECT  # 支付宝
  - PROCESS-NAME,com.tencent.mm,DIRECT        # 微信支付
  - PROCESS-NAME,com.oplus.market,DIRECT      # 应用商店
```

**Pitfall**: `PROCESS-NAME` rules only work in TUN (VPN) mode, not HTTP/SOCKS proxy mode.

A complete optimized FlClash config with all settings is at:
- Desktop: `C:\Users\state\hermes-mcp\clash_config\flclash_optimized.yaml`
- Phone: `/sdcard/Download/flclash_optimized.yaml`

### Deploying FlClash Control MCP

```bash
# In Termux:
cp /sdcard/hermes-mcp/flclash_mcp/flclash_server.py ~/

# Verify Clash API is reachable:
python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:9090/version').read())"

# Run in HTTP mode for testing:
python ~/flclash_server.py --http --port 8585

# For Kelivo (stdio mode):
# command: python
# args: ["/data/data/com.termux/files/home/flclash_server.py"]
# env: {"CLASH_API_URL": "http://127.0.0.1:9090", "PROXY_GROUP": "🚀 智能选择"}
```

**Pitfall**: Clash REST API only listens on 127.0.0.1 by default — MCP server must run on the phone itself (Termux) to access it. Cannot control FlClash from a desktop-side MCP.

**Pitfall**: `auto_route` may fail on non-Premium Clash versions that don't support dynamic rule addition. Fallback: print the rule text for manual entry in FlClash UI.

### Sending Commands to Termux When Broadcast Intents Fail

On Chinese OEM ROMs, `am broadcast` to Termux's `RunCommandService` may not work. Alternative:

```bash
# Type command via input (Termux must be in foreground)
adb shell input text "pkg update"
adb shell input keyevent 62   # Space
adb shell input keyevent 66   # Enter

# For complex commands, write a script to /sdcard/ first, then run it:
adb shell "am broadcast -n com.termux/.app.RunCommandService \
  -a com.termux.RUN_COMMAND --es cmd 'sh /sdcard/setup.sh'"
```

**Pitfall**: `adb shell input text` has poor special character support. Use `/sdcard/` scripts for complex multi-line commands.

## Data Backends Reference

### A. Gadgetbridge (BLE Wearable Data)

[Gadgetbridge](https://gadgetbridge.org) is an open-source Android app that connects to smart bands/watches via BLE.

```bash
# Gadgetbridge database location:
/data/data/nodomain.freeyourgadget.gadgetbridge/databases/gadgetbridge.db

# Export to shared storage (from Gadgetbridge UI):
# Settings → Export database → saves to /sdcard/gadgetbridge/
```

**Key tables**: `HUAMI_HR_DATA` (heart rate), `HUAMI_STEPS_DATA` (steps), `MI_BAND_ACTIVITY_SAMPLE` (sleep/activity), `DEVICE` (device info).

**Pitfall**: Gadgetbridge's database is in its private app data directory — **not accessible** without root. You must use Gadgetbridge's **Export** feature (Settings → Export database) to create a copy on shared storage.

**Pitfall**: On first install, open Gadgetbridge and pair your device before the database is created. The public `/sdcard/Android/data/` directory is created on first run.

### B. Huawei Health Kit Cloud API

For devices paired with Huawei Health app (Huawei Fit 4, GT series, Band series):

1. Register at [Huawei Developer](https://developer.huawei.com/consumer/en/)
2. Create project → AppGallery Connect → Enable Health Kit
3. Get OAuth2 client credentials (`client_id`, `client_secret`)
4. Set up the FastAPI OAuth bridge (see `references/huawei-health-mcp.md`)
5. Configure: `HUAWEI_CLIENT_ID` + `HUAWEI_CLIENT_SECRET` + `API_URL`

### C. Mock Data (Testing)

When no real data source is available, the MCP server should return realistic mock data so the agent integration can be developed and tested without the wearable paired.

## ADB Commands Cheatsheet

| Purpose | Command |
|---------|---------|
| List installed packages | `adb shell pm list packages \| grep termux` |
| Push file to phone | `adb push <local> /data/local/tmp/` |
| Pull file from phone | `adb pull /data/local/tmp/<file> <local>` |
| Install APK | `adb shell pm install /data/local/tmp/<apk>` |
| Install (session API) | `pm install-create -S <size> && pm install-write <sid> <name> <path> && pm install-commit <sid>` |
| Launch Termux | `adb shell am start -n com.termux/.app.TermuxActivity` |
| Run command in Termux | `adb shell am broadcast -n com.termux/.app.RunCommandService -a com.termux.RUN_COMMAND --es cmd '<command>'` |
| Type text (Termux open) | `adb shell input text "command" && adb shell input keyevent 66` |
| Type text (path safe) | `adb shell input text "cd /data/data/com.termux/files/home && ls"` (avoid `~/`) |
| Keyboard keyevent `/` | `adb shell input keyevent 76` |
| Take phone screenshot | `adb exec-out screencap -p > phone.png` |
| Check install settings | `adb shell settings get global install_non_market_apps` |

## Pitfalls

### ADB Install Blocks on OEM ROMs

OnePlus ColorOS and other OEM ROMs show a confirmation dialog when installing APKs from unknown sources. The `pm install` command waits indefinitely for user interaction. **Solution**: Use the session-based API (`pm install-create/write/commit`) or use `-r -t` flags and ensure `install_non_market_apps=1` in global settings.

### Python `mcp` Package Fails on Termux (Rust/pydantic-core)

`pip install mcp` fails in Termux with `pydantic-core` build errors because it requires Rust compilation via `maturin`. **This is not fixable** — Termux doesn't ship a Rust toolchain. Instead, write servers that use ONLY Python stdlib (`socket`, `json`, `http.server`, `socketserver.ThreadingMixIn`). See the raw socket template in Step 3.

### SO_REUSEADDR Bug on Python 3.14/Termux

Class-level `allow_reuse_address = True` on `ThreadingMixIn` subclasses **does not work** on Python 3.14 in Termux. The port stays in `TIME_WAIT` after process exit, causing `[Errno 98] Address already in use` on restart — even `port+1` fails because both ports are in TIME_WAIT. Fix: override `server_bind()` to set `SO_REUSEADDR` explicitly before the parent's bind:

```python
class ThreadedServer(ThreadingMixIn, HTTPServer):
    def server_bind(self):
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try: self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
        except: pass
        HTTPServer.server_bind(self)
```

Or use the raw socket pattern (see Step 3) which sets both options directly on the socket.

### Naming Collision: Single-letter Attrs vs Methods (Python)

If your E class uses single-letter field names (`a` = attribute, `a()` = method), Python method definitions **override** the same-name attribute. The attribute `self.a = 0.3` gets overridden by `def a(self, ...)`. This causes `TypeError: unsupported operand type(s) for *: 'method' and 'float'` when another method tries `self.a * 0.3`.

```python
# WRONG — self.a is both attr=0.3 and method a():
class E:
    d=0.5; s=0.5; a=0.3  # ← attribute
    def a(self, ty, it=0.5):  # ← METHOD overrides attribute!
        ...
    def t(self):
        s = self.a * 0.3  # self.a is now the METHOD, not 0.3!
        # → TypeError

# FIXED — rename methods to avoid attr clashes:
class E:
    d=0.5; s=0.5; a=0.3
    def affect(self, ty, it=0.5):  # renamed from a()
        ...
    def temp(self):  # renamed from t()
        s = self.a * 0.3  # self.a = 0.3 ✓
```

### ColorOS/Kelivo MCP Connection Issues — Debug Flow

When Kelivo shows "connection failed" / "Transport disconnected" / "Connection timed out":

**Step 1: Is the server actually listening?**
```bash
ss -tlnp | grep <YOUR_PORT>
# Should show: LISTEN 0 0 0.0.0.0:<PORT> 0.0.0.0:*
ps -ef | grep python | grep server
# Should show your server process running
```

**Step 2: Test from desktop via phone LAN IP**
```bash
curl -s --max-time 5 -X POST -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' \
  "http://<PHONE_LAN_IP>:<PORT>/mcp"
```
- If this returns tools → Server is working, the issue is on the phone side (Kelivo config)
- If connection refused/timeout → Termux port is blocked (see below)

**Step 3: Check Kelivo config format**
Kelivo expects `streamableHttp` type with `/mcp` path suffix:
```json
{
  "name": "服务名",
  "type": "streamableHttp",
  "isActive": true,
  "baseUrl": "http://<IP>:<PORT>/mcp"
}
```
- Type MUST be `streamableHttp` (not `sse`, not `stdio`)
- URL MUST end with `/mcp`
- Both `127.0.0.1` and LAN IP work — try both

**Step 4: Check server response to empty-body requests**
Kelivo sends an empty POST as a discovery check. Server must return a valid init response for empty body. If not, Kelivo disconnects immediately.

**Step 5: Update VIVICA_SOUL.md for tool activation**
If tools are listed in Kelivo but never called in conversation, the issue is the system prompt. Mobile AI agents (Kelivo) need **explicit tool usage instructions** in `/sdcard/kelivo/VIVICA_SOUL.md` — per-tool trigger patterns (user says X → call tool Y) and argument values. Desktop agents infer from descriptions; mobile ones don't. Add a dedicated section like `## 情绪工具使用指南` with rules for when to call each tool and what parameters to pass.

**Known limitation — Termux port blocking on ColorOS:**
On OnePlus/OPPO ColorOS (and possibly other Chinese OEM ROMs), Python servers running in Termux that listen on `0.0.0.0:PORT` are **not reachable** from other Android apps or from LAN machines, even though `ss -tlnp` shows them listening. LoverConnect (native Kotlin app, port 5000) works because it's a proper Android `ForegroundService` with unrestricted network access.

**Workarounds that DO NOT work:**
- Changing port number
- Using `127.0.0.1` vs `0.0.0.0`
- ADB port forwarding (`adb forward`)
- `termux-wake-lock`

**Workaround that DOES work:** Use the HTTP keep-alive loop (see "HTTP Keep-Alive" section below) — this allows multiple JSON-RPC requests on a single TCP connection, which avoids the need for the client to reconnect.

### ADB `input text` Garbles `~/` on Chinese Keyboards

When typing Termux commands via ADB `input text`, paths starting with `~/` get garbled because the Chinese keyboard intercepts the `/` character:

```bash
adb shell input text "cd ~/hermes-mcp"
# Result: "cd //hermes-mcp"  ← broken, directory not found
```

Workarounds:
- Use full absolute path: `/data/data/com.termux/files/home/hermes-mcp/`
- Use `$HOME` variable: `cd $HOME/hermes-mcp`
- Write a script to `/sdcard/script.sh` and run `sh /sdcard/script.sh`
- Use `adb shell input keyevent 76` for `/` (KEYCODE_SLASH) — limited reliability

### Termux Cannot Access /sdcard/ Initially

Run `termux-setup-storage` once and accept the permission dialog. This creates `~/storage/shared` → `/sdcard/`.

### Termux Process Death

Android kills background Termux processes aggressively. Use `termux-wake-lock` to prevent doze, or configure battery optimization exclusion for Termux in Android settings.

### MCP Server Needs Internet Access

For cloud API backends (Huawei Health Kit), the server needs internet access. On phone, this means WiFi or mobile data must be active. For local Gadgetbridge data, no internet needed.

### Python `mcp` Package Version

The `@mcp.server.Server` API changed between versions. Test with `python -c "import mcp; print(mcp.__version__)"`. The current `mcp>=1.0.0` uses the `Server` class with `list_tools`/`call_tool` decorator pattern shown above.

## Reference Files

This skill ships with:
- `references/huawei-fit4-health-mcp.md` — Full session-specific integration guide: Huawei Fit 4 + Gadgetbridge + Kelivo, data sources comparison, phone deployment constraints (OnePlus ColorOS), and MCP tool inventory.
- `references/flclash-mcp-pattern.md` — FlClash control MCP: GFW blocked site list, Clash REST API reference, optimized config guide, and known issues.

## Verification Checklist

- [ ] Termux installed and `python --version` works
- [ ] `pip install mcp` succeeds
- [ ] Server starts with `MOCK_DATA=1` without errors
- [ ] `/tools` or tools/list returns the expected tool list
- [ ] Each tool returns structured JSON data
- [ ] Tool names don't conflict with existing MCPs (check current config for server name overlap)
- [ ] Agent memory is NOT modified by MCP tools (all state stays in MCP process)
- [ ] Phone agent (Kelivo) can connect to the MCP server
- [ ] For real data: Gadgetbridge paired and database exported, OR Huawei Health Kit credentials configured
- [ ] For emotion MCP: `affect_emotion` changes temperature as expected, `get_emotion_temperature` returns neurotransmitter state
