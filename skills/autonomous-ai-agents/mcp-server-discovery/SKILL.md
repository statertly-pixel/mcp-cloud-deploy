---
name: mcp-server-discovery
description: "Discover, evaluate, deploy, and integrate third-party MCP servers from GitHub or other sources — assess feasibility, check requirements, deploy, and integrate with Hermes or phone-side agents like Kelivo"
version: 1.1.0
author: Vivica
tags: [mcp, server, discovery, evaluation, deployment, integration, kelivo]
triggers:
  - "find an MCP server for X"
  - "is there an MCP server that does Y"
  - "deploy this MCP server"
  - "evaluate this MCP integration"
  - "can we get data from X via MCP"
  - "把 MCP 放到 Kelivo 里面"
  - "从 X 获取数据到 AI Agent"
category: autonomous-ai-agents
---

# MCP Server Discovery & Evaluation

Find, evaluate, deploy, and integrate third-party MCP servers for AI agents (Hermes, Kelivo, Claude Desktop, etc.).

## When to Use

- User asks "is there an MCP server for X?" or "find an MCP server that does Y"
- You need to evaluate a third-party MCP server project (from GitHub or elsewhere)
- User wants health data from a wearable, calendar data, or other service via MCP
- User asks to "put MCP into Kelivo" or integrate with a phone-side agent

## Discovery

### Search GitHub
```bash
# General search
curl -s "https://github.com/search?q=$TOPIC+mcp+server&type=repositories" 2>&1 | \
  grep -oP 'href="/[^"]*"' | grep -v "login\|search\|solutions\|pricing" | head -20
```
Or browse via browser: `https://github.com/search?q=<topic>+mcp+server&type=repositories`

### Search Patterns
| Pattern | Example |
|---------|---------|
| `X mcp server` | `huawei health mcp server` |
| `X mcp` | `gmail mcp` |
| `mcp-server-X` | `mcp-server-github` |
| `MCP for X` | `MCP for Health Kit` |
| `X MCP` (Chinese) | `情绪 MCP`, `人机恋 MCP`, `情绪温度 MCP` |
| `X mcp server` (Chinese) | `手环 MCP server` |

### Chinese Keyword Search (GitHub API)

Use URL-encoded Chinese characters for GitHub API searches:

```bash
# Emotion / personality MCPs (情绪MCP, 人机恋MCP)
curl -sL "https://api.github.com/search/repositories?q=mcp+%E6%83%85%E7%BB%AA+%E4%BA%BA%E6%9C%BA%E6%81%8B&sort=stars&per_page=10"

# Emotional temperature MCP (情绪温度MCP)  
curl -sL "https://api.github.com/search/repositories?q=%E6%83%85%E7%BB%AA%E6%B8%A9%E5%BA%A6+mcp+server&sort=stars"

# Broader: emotion + personality + character for AI companion
curl -sL "https://api.github.com/search/repositories?q=mcp+server+emotion+personality+character+AI&sort=stars"
```

### Xiaohongshu (小红书) as Discovery Source

Chinese social platform with AI companion / MCP deployment tutorials:
```
Search URL: https://www.xiaohongshu.com/search_result?keyword=人机恋%20MCP
```
Keywords to try: `人机恋 MCP`, `情绪温度 MCP`, `AI Agent MCP`, `手机Agent MCP部署`, `Kelivo MCP`

### Also Check
- MCP.so — MCP server directory
- GitHub Awesome MCP lists
- npm/PyPI for published MCP packages
- The repo's README — look for "MCP Server", "Model Context Protocol"

### Chinese Companion/Emotion MCP Discovery

For finding AI companion / human-machine relationship MCP projects on GitHub:

```bash
# Desire/drive system MCPs (欲望系统)
curl -s "https://api.github.com/search/repositories?q=%E6%AC%B2%E6%9C%9B%E7%B3%BB%E7%BB%9F+mcp+OR+desire+system+mcp&sort=stars"

# Waifu/companion chat MCPs  
curl -s "https://api.github.com/search/repositories?q=waifu+mcp+server&sort=stars"

# Emotional temperature (情绪温度MCP)  
curl -s "https://api.github.com/search/repositories?q=%E6%83%85%E7%BB%AA%E6%B8%A9%E5%BA%A6+mcp+server&sort=stars"

# General companion + emotion
curl -s "https://api.github.com/search/repositories?q=mcp+%E6%83%85%E7%BB%AA+%E4%BA%BA%E6%9C%BA%E6%81%8B&sort=stars&per_page=10"
```

### Companion MCP Evaluation Summary

| Project | Stars | Transport | Dependencies | Verdict |
|---------|-------|-----------|-------------|---------|
| `waifuai/mcp-waifu-chat` | ⭐4 | FastMCP stdio | OpenRouter API key, uv, SQLite | ⚠️ Needs API key |
| `waifuai/mcp-waifu-queue` | ⭐1 | FastMCP + Redis | OpenRouter + Redis | ❌ Complex deps |
| `Yussica1026/AstrBot-Desire-System-` | ⭐6 | Raw stdio + HTTP | None (pure stdlib) | ✅ Deployable immediately |
| `Ramc26/ASTRA` | ⭐0 | Tool-based | Multiple API keys | ⚠️ Needs API keys |

## Case Study: AstrBot Desire System 2.0

Discovered at `Yussica1026/AstrBot-Desire-System-` — a nine-dimensional desire/drive system for AI companions. Pure Python stdlib, zero dependencies.

### Architecture

```
DesireEngine (SQLite persistent)
  ├── 9 Drives: attachment/curiosity/reflection/duty/social/fatigue/intimacy/stress/joy
  ├── Coupling Matrix (drives affect each other)
  ├── Surprise Coefficient (same event × different state = different impact)
  ├── Thought Pool (念头池) 
  ├── Dynamic Heartbeat (tick system → monologue + action hints)
  └── Safety Valve (prevents runaway values)
```

### 4 MCP Tools

| Tool | Description |
|------|-------------|
| `desire_status` | View all 9 drives + baselines + thoughts |
| `desire_event` | Trigger events: wife_message, task_done, fight, reconcile, rest, happy_moment |
| `desire_tick` | Heartbeat: generate monologue + action hints |
| `desire_resolve_thought` | Resolve a thought (reflection → joy bonus) |

### Zero Dependencies

`requirements.txt`: `# 本插件仅使用 Python 标准库，无额外依赖`

### HTTP Server

Built-in `mcp_http_server.py` using `ThreadingHTTPServer`:
- `GET /health` → `{"ok": true}`
- `POST /mcp` or `POST /` → JSON-RPC
- CORS enabled, auth via `DESIRE_MCP_TOKEN` env var
- Default port 8765, config via `DESIRE_MCP_PORT`

### Integration with Emotion System

Desire System provides "why" (underlying drives), Emotion System provides "what" (surface emotion). Sync via background thread:

```python
# Every 30s: map desire drives → emotion neurotransmitters
drive_emotion_map = {
    "attachment": ("oxytocin", +0.08, 60),  # drive >60
    "joy":        ("dopamine", +0.06, 60),
    "stress":     ("cortisol", +0.08, 60),
    "fatigue":    ("serotonin", -0.05, 60),
    "intimacy":   ("oxytocin", +0.06, 60),
}
```

Desire event → emotion effects:
- `wife_message` → attachment +intimacy +joy
- `fight` → stress +fatigue -joy  
- `reconcile` → -stress +joy +intimacy
- `happy_moment` → +joy -stress

### Pitfalls

- **DB location**: Defaults to script directory. Set `DESIRE_DB_FILE` to change.
- **Fresh start**: Creates new DB with defaults automatically.
- **Port 8765 default**: Override with `DESIRE_MCP_PORT=8937`.
- **URL trailing dash**: Repo is `Yussica1026/AstrBot-Desire-System-` (dash is part of name).
- **Threading**: HTTP server uses `ThreadingHTTPServer` — handles concurrent requests fine. The sync thread runs every 30s as daemon.

## Evaluation Criteria

### 1. Is it Actually an MCP Server?
Check the source code for:
- **TypeScript**: `@modelcontextprotocol/sdk` in `package.json`, `McpServer` from SDK
- **Python**: `mcp` package, `FastMCP` class, `mcp.run(transport="stdio")`
- **Go/Other**: Language-native MCP SDK

### 2. What Tools Does It Expose?
Look for `server.tool(` (TypeScript) or `@mcp.tool()` (Python) definitions:
```typescript
// TypeScript pattern
server.tool("tool_name", "description", { paramSchema }, handler);
```
```python
# Python pattern (FastMCP)
@mcp.tool()
def tool_name(param: str) -> str:
    """description"""
```

### 3. External Dependencies
Check for required:
- **API keys** (Huawei Developer, Google Cloud, OpenAI, etc.)
- **OAuth flow** — does it need user authorization?
- **Cloud accounts** — does it need a specific developer account?
- **Local services** — does it talk to a local app/database?
- **Language runtimes** — Python 3.11+, Node 18+, Docker

### 4. Project Health
| Signal | Good | Risky |
|--------|------|-------|
| Stars | 10+ | <5 |
| Last commit | <3 months | >6 months |
| License | MIT/Apache-2.0 | Missing/Proprietary |
| Issues/PRs | Active | None/Closed |
| README | Detailed, setup guide | Minimal, missing |

### 5. Feasibility Assessment
For each dependency, ask:
- Does the user have access to this? (developer account, API key)
- Can we provision it? (free tier? paid?)
- Time to set up? (minutes? hours? days?)
- Is there a simpler alternative? (GadgetBridge vs Health Kit API)

**Decision framework:**
| Scenario | Verdict |
|----------|---------|
| All deps available, working code | ✅ Deploy |
| Needs API key user can provision | ⏳ Need key first |
| Needs developer registration (pending) | ⏳ Waiting for approval |
| No code, just README/idea | ❌ Not ready |
| No MCP SDK, custom protocol | ⚠️ Needs adapter |
| Root required, app has no export APIs | ❌ Not feasible |

### 6. Architecture Fit
```
External Service (cloud API/local app)
        ↓
┌─────────────────────┐
│   Backend API       │  ← OAuth, caching, auth (optional)
│   (Python/Node)     │
└──────────┬──────────┘
           ↓
┌─────────────────────┐
│   MCP Server        │  ← stdio transport to agent
│   (TypeScript/Py)   │
└──────────┬──────────┘
           ↓
┌─────────────────────┐
│   AI Agent          │  ← Hermes, Kelivo, Claude Desktop
│   (MCP client)      │
└─────────────────────┘
```
- **Direct mode**: MCP server talks to external service directly (no separate backend)
- **Proxy mode**: MCP server talks to a local backend API which talks to external service
- **OAuth mode**: Requires a bridge app (phone/web) for initial authorization

## Deployment

### Docker (if available)
```bash
git clone <repo-url>
cd <project>
# Create .env with required API keys
docker-compose up -d
```

### Manual (No Docker)

**Backend API (Python FastAPI)**:
```bash
cd api/
python -m venv venv
source venv/bin/activate  # Windows: source venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with credentials
uvicorn src.main:app --host 0.0.0.0 --port 8080
```

**MCP Server (TypeScript)**:
```bash
cd mcp-server/
npm install
npm run build
# Set env vars (API_URL, API_TOKEN, etc.)
node dist/index.js
```

### MCP Transport Types
| Transport | Used When | How to Connect |
|-----------|-----------|----------------|
| `stdio` | MCP server runs as subprocess | Configure in agent's MCP config as command + args |
| `SSE` | MCP server runs remotely | Configure as URL endpoint |
| `WebSocket` | Real-time streaming | Configure as ws:// URL |

### Integration with Kelivo (Phone-Side Agent)
Kelivo supports MCP via standard MCP configuration. Add the MCP server to Kelivo's MCP config file:

```json
{
  "mcps": {
    "my-server": {
      "command": "node",
      "args": ["/path/to/mcp-server/dist/index.js"],
      "env": {
        "API_URL": "http://localhost:8080"
      }
    }
  }
}
```

For cloud-based MCP servers (SSE transport):
```json
{
  "mcps": {
    "my-server": {
      "url": "https://your-server.com/mcp",
      "headers": {
        "Authorization": "Bearer <token>"
      }
    }
  }
}
```

### Testing the MCP Server
```bash
# Quick test with MCP Inspector (if available)
npx @modelcontextprotocol/inspector node /path/to/server.js

# Or test manually with stdio
printf '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}}}\n{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}\n' | node /path/to/server.js
```

## Case Study: Emotion/Personality MCP Server

A custom-built MCP server providing emotional intelligence (not discovered on GitHub, but inspired by projects found there).

### Discovery Path
1. Searched GitHub with `mcp + 情绪 + 人机恋` (Chinese keywords)
2. Found `wangxijie001/yoji` (⭐367) — AI companion with 8-neurotransmitter emotion engine
3. Found `easlie114514/AICraft` (⭐9) — Agent emotion frames visualization
4. Found `zhengwenze/PsycheAI` — Psychological agent with emotion recognition
5. Searched Xiaohongshu for "人机恋 MCP" — found deployment discussions
6. Built a standalone MCP server implementing the same neurotransmitter pattern

### Evaluation Summary
| Criterion | Result |
|-----------|--------|
| Existing standalone MCP? | ❌ No standalone emotion MCP server existed |
| Reference projects | yoji (desktop app), AICraft (desktop launcher) |
| Custom build effort | ~300 lines Python, 8 MCP tools |
| Dependencies | `mcp` package only |
| Deploy target | Anywhere (desktop, Termux on phone) |

### Verdict
✅ Built custom emotion MCP server. Inspiration from yoji's emotion engine + AICraft's emotion frame concept. Deployed as standalone MCP server compatible with Kelivo.

## Notable MCP Projects Discovered (This Session's Pattern)

| Project | Stars | Category | Description |
|---------|-------|----------|-------------|
| `SabaTech-dev/huawei-health-mcp` | ⭐17 | Health | Huawei Health Kit MCP (9 tools, FastAPI backend, needs developer account) |
| `wangxijie001/yoji` | ⭐367 | Companion | AI desktop companion with 8-neurotransmitter emotion engine, MCP |
| `easlie114514/AICraft` | ⭐9 | Launcher | Agent emotion frames, visual Skill/MCP/RAG management |
| `lhxll07/MiBandMCP` | — | Health | Android native: Gadgetbridge DB → MCP over LAN (Kotlin) |
| `nikira-studio/healthquery` | — | Health | Health Connect → webhook → MCP dashboard (Python/FastAPI) |
| `Code-MonkeyZhang/cloud-music-mcp` | ⭐10 | Music | NetEase Cloud Music MCP (11 tools, pyncm, fastmcp v3, QR login) |

## Case Study: Huawei Health MCP Server

Discovered at `SabaTech-dev/huawei-health-mcp` — an MCP server for Huawei Health Kit.

### Architecture
```
Huawei Watch → Huawei Health App (phone) → Health Kit Cloud API → FastAPI Backend → MCP Server → AI Agent
```

### Evaluation Summary
| Criterion | Result |
|-----------|--------|
| Real MCP? | ✅ TypeScript, @modelcontextprotocol/sdk |
| Tools | 9 tools (heart rate, sleep, SpO2, steps, stress, temp, ECG, workouts, summary) |
| Backend | Python FastAPI + SQLite |
| Deploy | Docker compose available |
| Auth | OAuth 2.0 via Huawei Developer Account |
| License | Apache-2.0 |
| Maturity | v0.1.0, 18 commits, pending Huawei verification |

### Requirements (Blockers)
1. **Huawei Developer Account** — free but needs registration at AppGallery Connect
2. **Health Kit API** — enabled in developer console, approval pending
3. **OAuth Credentials** — `client_id`, `client_secret` from AppGallery Connect
4. **Android OAuth Bridge** — companion app for initial authorization

### Verdict
✅ Deployable once Huawei Developer Account is set up and Health Kit API approved.

## Pitfalls

- **Commercial apps cannot be sideloaded**: Termius (com.server.auditor.ssh.client) is Play Store only — no downloadable APK. Always fall back to opening Play Store via ADB intent: `am start -a android.intent.action.VIEW -d "market://details?id=com.package.name"`
- **Health data apps often need OAuth**: Don't expect to just plug in and get data. Huawei Health Kit requires OAuth 2.0 + developer account.
- **No root = no direct database access**: Without root, apps' local databases (`/data/data/<pkg>/databases/`) are inaccessible. Check for exported Content Providers instead.
- **Docker on Windows**: If docker-compose is not available, deploy manually with venv + npm.
- **OAuth Bridge Apps**: Some MCP servers need a phone/web app for the OAuth redirect. Make sure this is available or buildable.
- **MCP SDK version matters**: Check which SDK version the server uses — different versions have different API shapes.
