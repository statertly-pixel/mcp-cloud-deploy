# MCP Gateway Pattern — Complete Reference

## Overview

A proxy gateway that exposes stdio-based MCP servers via HTTP (streamableHttp transport). Enables remote clients (phone agents, other machines) to call desktop MCP tools without modifying the original server.

## Files

All files from a real deployment on Windows:

```
C:\Users\state\hermes-mcp\
├── mcp_gateway.py              # Gateway server (Python stdlib, zero deps)
├── start_gateway.bat            # Launch script (pythonw, /HIGH prio)
├── start_chrome_mcp.bat         # Chrome CDP launcher
├── start_chrome_bridge.bat      # Chrome MCP bridge launcher
├── start_mcp_all.bat            # All-in-one startup
├── task.xml                     # Task Scheduler XML (admin install)
├── install_startup.bat          # Startup folder installer (no admin)
├── create_startup_shortcut.ps1  # PS script to create shortcut
├── update_shortcut.ps1          # PS script to update shortcut
├── task.xml                     # Task Scheduler XML (restart-on-failure)
├── install_task.bat             # Batch to register scheduled task
├── install_task.ps1             # PS to register scheduled task (self-elevating)
├── chrome_mcp_bridge.py         # Chrome MCP bridge via CDP
└── test_backend.py              # Quick backend test
```

## Gateway Script Architecture

The gateway (`mcp_gateway.py`) has three components:

### 1. MCPSubprocess

Wraps a stdio MCP server as a subprocess with:
- PYTHONPATH cleanup (strips Hermes venv)
- Auto-restart on crash (detected via empty stdout read)
- Thread-safe communication (per-process lock)
- Stderr logging to file

### 2. MCPBridge

Lifecycle management:
- Auto-initializes backend on startup (sends `initialize`, receives caps)
- Handles client `initialize` → returns merged capabilities
- Forwards `tools/*` calls to backend
- Responds to `notifications/initialized`

### 3. MCPHTTPHandler

HTTP/1.1 streamableHttp transport:
- POST to `/` or `/mcp` → MCP JSON-RPC
- GET `/health` → `{"status": "ok", "pid": ...}`
- GET `/tools` → tools list from backend
- CORS headers on all responses
- `ThreadingHTTPServer` for concurrent clients

## Auto-Start on Windows

### No Admin (Recommended)

1. Create shortcut in `shell:startup`:
```powershell
$ws = New-Object -ComObject WScript.Shell
$sc = $ws.CreateShortcut("$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Startup\MCP-Gateway.lnk")
$sc.TargetPath = "C:\Users\state\hermes-mcp\start_gateway.bat"
$sc.WorkingDirectory = "C:\Users\state\hermes-mcp"
$sc.WindowStyle = 7; $sc.Save()
```

2. Startup batch (`start_gateway.bat`):
```batch
@echo off
start "" /REALTIME /B /WAIT "C:\Python314\pythonw.exe" mcp_gateway.py --port 8932
```

### Priority Levels

Windows `start` command priority classes, from highest to lowest:

| Flag | Priority Class | Use Case |
|------|---------------|----------|
| `/REALTIME` | `REALTIME_PRIORITY_CLASS` | Latency-sensitive MCP servers (emotion, companion, proxy) |
| `/HIGH` | `HIGH_PRIORITY_CLASS` | Most MCP servers (gateway, chrome bridge, scrape) |
| `/NORMAL` (default) | `NORMAL_PRIORITY_CLASS` | Non-critical services |
| `/LOW` | `IDLE_PRIORITY_CLASS` | Background batch jobs |

**Caveat**: `/REALTIME` can starve system processes if the server consumes 100% CPU. Safe for IO-bound MCP servers (emotion, proxy gateway). Use `/HIGH` for CPU-heavy tools (Chrome, image processing).

### All-in-One Startup

Multiple MCP services started from a single batch:

```batch
@echo off
set PYTHON="C:\Python314\pythonw.exe"

start "Gateway" /REALTIME /MIN %PYTHON% mcp_gateway.py --port 8932
start "Emotion" /REALTIME /MIN %PYTHON% emotion_server.py
start "Web" /HIGH /MIN %PYTHON% web_mcp.py
start "Search" /HIGH /MIN %PYTHON% search_mcp.py
```

Named windows (`start "ServiceName" ...`) help identify processes in Task Manager.

### Admin (Task Scheduler, with crash recovery)

XML with restart-on-failure:
```xml
<Task version="1.4">
  <Triggers>
    <LogonTrigger><Enabled>true</Enabled><Delay>PT30S</Delay></LogonTrigger>
  </Triggers>
  <Settings>
    <RestartOnFailure><Interval>PT1M</Interval><Count>3</Count></RestartOnFailure>
  </Settings>
  <Actions><Exec><Command>"C:\...\start_gateway.bat"</Command></Exec></Actions>
</Task>
```

Install: `schtasks /Create /TN "MCP-Gateway" /XML "task.xml" /F`

## PYTHONPATH Fix

Hermes sets `PYTHONPATH` to `hermes-agent;hermes-agent\venv\Lib\site-packages`. The venv may have pydantic-core incompatible with your Python version.

Fix in code:
```python
env = os.environ.copy()
if "PYTHONPATH" in env:
    parts = env["PYTHONPATH"].split(os.pathsep)
    clean = [p for p in parts if "hermes-agent" not in p and "venv" not in p]
    if clean: env["PYTHONPATH"] = os.pathsep.join(clean)
    else: del env["PYTHONPATH"]
```

## Diagnostic

Test backend standalone:
```bash
python3 -c "
import subprocess, json
p = subprocess.Popen([sys.executable, 'backend.py'], stdin=..., stdout=..., env=clean_env)
p.stdin.write(json.dumps({'method':'tools/list','id':1})+'\n')
line = p.stdout.readline()
print(line)
"
```

Check gateway health:
```bash
curl http://127.0.0.1:8932/health
curl -X POST http://127.0.0.1:8932/ -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
```

## Port Conflicts

```bash
netstat -ano | grep 8932  # Shows LISTENING PIDs
taskkill /F /PID <pid>    # Kill stale process
```
