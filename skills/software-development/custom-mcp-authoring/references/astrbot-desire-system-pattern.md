# AstrBot Desire System 2.0 — Deployment Reference

Repository: `Yussica1026/AstrBot-Desire-System-` (trailing dash is part of name)
License: Not specified (public repo, no license file)
Dependencies: **Zero** — pure Python stdlib
Language: Python 3.10+

## Architecture

```
┌─────────────────────────────────────────┐
│  DesireEngine                           │
│  ├── 9 Drive Dimensions (0-100)         │
│  ├── Coupling Matrix (drive × drive)    │
│  ├── Surprise Coefficient               │
│  ├── Thought Pool                        │
│  ├── Dynamic Heartbeat (tick system)    │
│  └── Safety Valve                        │
└────────────────┬────────────────────────┘
                 │
    ┌────────────┴────────────┐
    │                         │
    ▼                         ▼
SQLite DB              MCP Server
(desire_system.db)     (stdio or HTTP)
```

## Nine Drive Dimensions

| Dimension | Meaning | Baseline |
|-----------|---------|----------|
| attachment | 依恋、想念、分离焦虑 | 35 |
| curiosity | 好奇心 | 45 |
| reflection | 内省欲 | 40 |
| duty | 责任感 | 45 |
| social | 社交欲 | 40 |
| fatigue | 疲劳 | 25 |
| intimacy | 亲密欲 | 35 |
| stress | 压力 | 25 |
| joy | 快乐 | 35 |

All values 0-100. Events push values away from baseline. Coupling matrix propagates changes between dimensions.

## Deploying the HTTP Server

```bash
cd /path/to/AstrBot-Desire-System-

# Default port 8765
python3 mcp_http_server.py

# Custom port
DESIRE_MCP_PORT=8937 python3 mcp_http_server.py
```

The HTTP server:
- Listens on `0.0.0.0` 
- Accepts POST at `/` or `/mcp`
- JSON-RPC protocol (same as all MCP servers)
- CORS headers
- Optional auth via `DESIRE_MCP_TOKEN` env var (Bearer token)
- `ThreadingHTTPServer` — handles concurrent requests
- Prints startup message to stdout

## 4 MCP Tools

### desire_status
Returns all drives, baselines, thoughts, tick count, and coupling state.

### desire_event(event_type)
Trigger drive changes. Event types:
- `wife_message` — received message from loved one
- `task_done` — completed a task
- `fight` — argument/conflict
- `reconcile` — made up after conflict
- `rest` — took a break
- `happy_moment` — joyful experience
- `new_discovery` — found something interesting
- `creative_work` — completed creative output

### desire_tick()
Run one heartbeat cycle. Returns:
- Tick count
- Drive changes from coupling matrix
- Inner monologue (string)  
- Action hints (list of {action, priority})
- Next interval in seconds

### desire_resolve_thought(thought_text)
Resolve a thought from the pool. Reflection-type thoughts give a small joy bonus.

## Integration Pattern: Emotion + Desire Unification

### Architecture Decision

Rather than running Desire System and Emotion System as independent servers, integrate them with a light sync layer:

```
User Input
    │
    ├─▶ Desire System (why? — drives, motivation, thought pool)
    │   ├── desire_event("wife_message")     ← classify input as event
    │   ├── desire_tick()                    ← heartbeat + monologue
    │   └── desire_resolve_thought()         ← clear processed thoughts
    │
    ├─▶ Emotion System (what? — neurotransmitters, mood, relationship)
    │   ├── context_analyze(text)            ← keywords → neurotransmitter deltas
    │   ├── companion_respond(text)          ← generate reply
    │   └── get_relationship_status()        ← track relationship level
    │
    └─▶ Sync Thread (every 30s)
        ├── desire.drives → emotion.neurotransmitters
        └── emotion.intimacy → desire.intimacy baseline
```

### Sync Mapping

```python
SYNC_MAP = {
    # desire_drive: (emotion_nt, delta, threshold)
    "attachment": ("oxytocin", +0.08, 60),  # if drive >60
    "joy":        ("dopamine", +0.06, 60),
    "stress":     ("cortisol", +0.08, 60),
    "fatigue":    ("serotonin", -0.05, 60),
    "intimacy":   ("oxytocin", +0.06, 60),
    "joy_low":    ("dopamine", -0.04, 20),  # if drive <20
}
```

### Phone Usage Flow (Kelivo)

For each user message, the phone agent calls in sequence:

1. `desire_event("wife_message")` — update drives
2. `context_analyze(text)` — update emotions from text
3. `desire_tick()` — generate monologue + action hints
4. `companion_respond(text)` — generate reply with emotional context
5. Reply to user

## File Structure

```
desire_system/
├── desire/                    # Core engine package
│   ├── __init__.py
│   ├── integration.py         # DesireEngine + DesireEvent definitions
│   └── ...
├── mcp_server.py              # Stdio MCP server class
├── mcp_http_server.py         # HTTP MCP server (portable)
├── main.py                    # AstrBot plugin (not needed for standalone)
├── requirements.txt           # "零依赖" (zero dependencies)
├── kelivo_mcp_config.example.json
├── rikkahub_mcp_config.json
├── TUTORIAL.txt
└── README.md
```

## Platform Caveats

| Platform | HTTP Server Works? | Stdio Server Works? |
|----------|-------------------|--------------------|
| Windows | ✅ Yes | ✅ Yes |
| Termux (Android) | ✅ Yes | ✅ Yes |
| Linux | ✅ Yes | ✅ Yes |
| macOS | ✅ Yes | ✅ Yes |

The HTTP server (`mcp_http_server.py`) is the recommended transport for remote agents. It:
- Does NOT need uvicorn/FastAPI/mcp package
- Does NOT need any pip install
- Runs on any Python 3.x

## Known Issues

- **DB locking**: SQLite with single process is fine. Do NOT run multiple instances pointing to same DB file.
- **Memory**: All state is in SQLite. No in-memory caches. Safe to restart.
- **Fresh start**: Deletes DB → starts fresh with baseline values.
- **Thought pool growth**: If never resolved, thoughts accumulate. Use `desire_resolve_thought` regularly.
