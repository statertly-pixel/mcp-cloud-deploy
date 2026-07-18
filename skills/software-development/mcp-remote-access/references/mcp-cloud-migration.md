# MCP Cloud Migration — Full Package Reference

Companion reference for **Approach E: Cloud Server Migration** in the main SKILL.md.
Contains the actual file structure, all 9 systemd service files, deploy script, and healthcheck
from a real migration of 8 MCP services from Windows desktop to Tencent Cloud (Ubuntu 22.04).

## Migration Architecture

```
Desktop (192.168.1.88, Windows) → Cloud Server (Ubuntu, public IP)

Before:
  Phone → Desktop LAN IP (:8932-8939, :9224)

After:
  Phone → Cloud Public IP (:8934, :8935, :8936, :8937, :8939, :8931, :9224, :8933)
  Phone → Desktop LAN IP (:8932) [computer-control stays local, or via tunnel]
```

## Audit Matrix (Which Service Goes Where)

| Port | Service | Script | Migrate? | Reason |
|------|---------|--------|----------|--------|
| 8934 | Emotion MCP v3 | `emotion_mcp/emotion_standalone.py` | ✅ | Pure stdlib, zero deps |
| 8935 | Web MCP | `web_mcp.py` | ✅ | Pure stdlib (bs4 optional) |
| 8936 | Search MCP | `search_mcp.py` | ✅ | Pure stdlib |
| 8937 | Desire System | `start_desire_system.py` + `desire_system/` | ✅ | Pure stdlib |
| 8939 | Firecrawl MCP | `firecrawl_local_mcp.py` | ✅ | Pure stdlib |
| 8933 | Unified Gateway | `unified_gateway.py` | ✅ | Pure stdlib |
| 8931 | CloudMusic MCP | `cloud_music/run_standalone.py` + `src/` | ✅ | Needs venv rebuild (FastMCP + pyncm) |
| 9224 | Chrome Bridge | `chrome_mcp_bridge.py` | ✅ | Needs `pip install websocket-client` + headless Chrome |
| 8932 | Computer Control | `mcp_gateway.py` → `computer-control.py` | ❌ | Windows-only (pyautogui/mss/OpenCV/Tesseract) |
| — | GPS MCP (phone) | Phone-side | ❌ | Phone GPS hardware |
| — | FlClash MCP (phone) | Phone-side | ❌ | Phone local Clash instance |

## Deployment Package Structure

```
deploy-mcp-to-cloud/
├── README.md                    # Deployment instructions
├── setup.sh                     # One-click deploy (Ubuntu)
├── healthcheck.sh               # Verify all services
├── requirements-base.txt        # `websocket-client` only
│
├── emotion_mcp/
│   └── emotion_standalone.py    # Pure stdlib, 22 tools
├── desire_system/
│   ├── mcp_http_server.py       # HTTP MCP server
│   ├── mcp_server.py            # Desire engine MCP binding
│   ├── start_desire_system.py   # Launcher (syncs with emotion)
│   └── desire/                  # Core desire/drive modules
│       ├── core.py
│       ├── integration.py
│       ├── monologue.py
│       ├── safety.py
│       ├── thoughts.py
│       └── tick.py
├── cloud_music/
│   ├── run_standalone.py        # HTTP server entry point
│   ├── run_http.py
│   ├── requirements-server.txt  # fastmcp, pyncm, Pillow, etc.
│   └── src/cloud_music_mcp/     # Full source tree
│       ├── api.py, auth.py, log.py, main.py
│       └── prompts/             # 12 prompt templates
│
├── web_mcp.py                   # :8935 — 5 tools
├── search_mcp.py                # :8936 — 4 tools
├── firecrawl_local_mcp.py       # :8939 — 5 tools
├── chrome_mcp_bridge.py         # :9224 — 2 tools
├── unified_gateway.py           # :8933 — aggregate
├── watchdog.py                  # Optional (systemd replaces it)
│
└── systemd/                     # 9 service files
    ├── emotion-mcp.service
    ├── web-mcp.service
    ├── search-mcp.service
    ├── desire-mcp.service
    ├── firecrawl-mcp.service
    ├── unified-gateway.service
    ├── cloudmusic-mcp.service
    ├── chrome-cdp.service
    └── chrome-bridge.service
```

## Cross-Platform Adaptations

### Log Paths

**Before** (Windows-only, fails on Linux):
```python
LOG_FILE = Path.home() / "AppData/Local/hermes/logs/web-mcp.log"
```

**After** (OS-aware):
```python
LOG_FILE = Path("/var/log/mcp/web-mcp.log") if os.name != "nt" else Path.home() / "AppData/Local/hermes/logs/web-mcp.log"
```

Apply to: `web_mcp.py`, `search_mcp.py`, `firecrawl_local_mcp.py`,
`emotion_mcp/emotion_standalone.py`, `chrome_mcp_bridge.py`,
`unified_gateway.py`, `cloud_music/run_standalone.py`.

### PYTHONPATH / sys.path Sanitization

**Before** (Windows-specific path string):
```python
sys.path = [p for p in sys.path if r"C:\\Users\\state\\AppData\\Local\\hermes\\hermes-agent\\venv" not in p]
```

**After** (portable substring match):
```python
sys.path = [p for p in sys.path if "hermes-agent" not in p]
```

### Hardcoded Windows Python Paths

Scripts referencing `pythonw.exe` or `C:\\Users\\state\\...\\pythoncore-3.14-64\\pythonw.exe` need their shebang or subprocess calls updated for Linux:

```python
# Before: subprocess calls hardcoded Windows python
# After (cloud): /usr/bin/python3 from apt
```

## systemd Service Files

Below are the 9 service files used in the deployment. Install to `/etc/systemd/system/`.

### emotion-mcp.service

```ini
[Unit]
Description=MCP Emotion v3
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/mcp-cloud
ExecStart=/usr/bin/python3 /opt/mcp-cloud/emotion_mcp/emotion_standalone.py
Restart=always
RestartSec=5
StandardOutput=append:/var/log/mcp/emotion-mcp.log
StandardError=append:/var/log/mcp/emotion-mcp.log

[Install]
WantedBy=multi-user.target
```

### web-mcp.service

```ini
[Unit]
Description=MCP Web Fetch/Scrape
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/mcp-cloud
ExecStart=/usr/bin/python3 /opt/mcp-cloud/web_mcp.py
Restart=always
RestartSec=5
StandardOutput=append:/var/log/mcp/web-mcp.log
StandardError=append:/var/log/mcp/web-mcp.log

[Install]
WantedBy=multi-user.target
```

### search-mcp.service

Same pattern as web-mcp, exec `search_mcp.py`, log to `/var/log/mcp/search-mcp.log`.

### desire-mcp.service (depends on emotion)

```ini
[Unit]
Description=MCP Desire System
After=network.target emotion-mcp.service
Requires=emotion-mcp.service

[Service]
Type=simple
User=root
WorkingDirectory=/opt/mcp-cloud
ExecStart=/usr/bin/python3 /opt/mcp-cloud/start_desire_system.py
Restart=always
RestartSec=5
StandardOutput=append:/var/log/mcp/desire-mcp.log
StandardError=append:/var/log/mcp/desire-mcp.log

[Install]
WantedBy=multi-user.target
```

### firecrawl-mcp.service

Same pattern, exec `firecrawl_local_mcp.py`, log to `/var/log/mcp/firecrawl-mcp.log`.

### unified-gateway.service

Same pattern, exec `unified_gateway.py`, log to `/var/log/mcp/unified-gateway.log`.

### cloudmusic-mcp.service (uses venv)

```ini
[Unit]
Description=MCP CloudMusic
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/mcp-cloud/cloud_music
ExecStart=/opt/mcp-cloud/cloud_music/.venv/bin/python3 /opt/mcp-cloud/cloud_music/run_standalone.py
Restart=always
RestartSec=5
StandardOutput=append:/var/log/mcp/cloudmusic-mcp.log
StandardError=append:/var/log/mcp/cloudmusic-mcp.log

[Install]
WantedBy=multi-user.target
```

### chrome-cdp.service (headless browser)

```ini
[Unit]
Description=Headless Chrome for CDP
After=network.target

[Service]
Type=simple
User=root
ExecStart=/usr/bin/google-chrome --remote-debugging-port=9223 --remote-allow-origins=* --headless --disable-gpu --no-first-run --no-default-browser-check --user-data-dir=/opt/mcp-cloud/chrome-profile
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### chrome-bridge.service (depends on Chrome)

```ini
[Unit]
Description=Chrome MCP Bridge
After=network.target chrome-cdp.service
Requires=chrome-cdp.service

[Service]
Type=simple
User=root
WorkingDirectory=/opt/mcp-cloud
ExecStart=/usr/bin/python3 /opt/mcp-cloud/chrome_mcp_bridge.py
Restart=always
RestartSec=5
StandardOutput=append:/var/log/mcp/chrome-bridge.log
StandardError=append:/var/log/mcp/chrome-bridge.log

[Install]
WantedBy=multi-user.target
```

## One-Shot Deploy Script (setup.sh)

Upload the whole `deploy-mcp-to-cloud/` directory to the server, then:

```bash
chmod +x setup.sh
sudo ./setup.sh
```

This script:
1. `apt update && apt install python3 python3-pip python3-venv`
2. Downloads + installs headless Chrome (for CDP bridge)
3. Installs `websocket-client` (for chrome bridge)
4. Creates CloudMusic virtualenv, installs FastMCP + pyncm + Pillow + requests
5. Copies all service files to /etc/systemd/system/
6. `systemctl enable && systemctl start` for all 9 services
7. Creates `/opt/mcp-cloud/` working directory
8. Creates `/var/log/mcp/` log directory

## Healthcheck Script

After deployment, verify all services with:

```bash
#!/bin/bash
SERVICES=(
  "8934:Emotion MCP"
  "8935:Web MCP"
  "8936:Search MCP"
  "8937:Desire System"
  "8939:Firecrawl MCP"
  "8933:Unified Gateway"
  "8931:CloudMusic MCP"
  "9224:Chrome Bridge"
)
OK=0; FAIL=0
for entry in "${SERVICES[@]}"; do
  PORT="${entry%%:*}"
  NAME="${entry##*:}"
  if curl -sf "http://127.0.0.1:$PORT/" -o /dev/null 2>/dev/null; then
    echo "  ✓ $NAME (:$PORT)"
    ((OK++))
  else
    echo "  ✗ $NAME (:$PORT) — NO RESPONSE"
    ((FAIL++))
  fi
done
echo "$OK ok / $FAIL failed"
```

## Cloud Server Spec Recommendation

| Provider | Product | Spec | Price (approx) |
|----------|---------|------|----------------|
| **Tencent Cloud** | Lighthouse | 2C4G 60GB SSD 5Mbps | ~80 CNY/mo |
| **Alibaba Cloud** | ECS | 2C4G 40GB SSD 5Mbps | ~90 CNY/mo |
| **Huawei Cloud** | HECS | 2C4G 40GB SSD 5Mbps | ~75 CNY/mo |

**Region**: Choose the one closest to you for lowest latency (Guangzhou / Shanghai for mainland China users).

**Security group inbound rules** (required):
- TCP 8930-8940 (all MCP service ports)
- TCP 9223-9224 (Chrome CDP + Bridge)
- TCP 22 (SSH, usually default)

## Unified Gateway Cloud Configuration

When deploying the Unified Gateway (:8933) on the cloud server, update its `BACKENDS` dict to only reference cloud-based services (not computer-control which stayed local):

```python
BACKENDS = {
    "emotion": {"url":"http://127.0.0.1:8934","desc":"22 tools: emotion"},
    "web": {"url":"http://127.0.0.1:8935","desc":"5 tools: web"},
    "search": {"url":"http://127.0.0.1:8936","desc":"4 tools: search"},
    "desire": {"url":"http://127.0.0.1:8937","desc":"4 tools: desire"},
    "firecrawl": {"url":"http://127.0.0.1:8939","desc":"5 tools: firecrawl"},
    "chrome-bridge": {"url":"http://127.0.0.1:9224","desc":"2 tools: chrome"},
}
```

## CloudMusic Virtualenv Dependencies

The cloud_music/ directory needs its own venv (the pre-built `.venv` on Windows won't transfer). Required packages:

```
fastmcp>=0.2.0
mcp[cli]>=1.2.0
qrcode>=7.4.0
Pillow>=10.0.0
requests>=2.31.0
pyncm @ git+https://github.com/Code-MonkeyZhang/pyncm.git
```

## Pitfalls Specific to Cloud Migration

### 1. Chrome --headless vs --disable-gpu
On a headless server, Chrome **must** run with `--headless` flag (no display). Add `--disable-gpu` to prevent GPU-related crashes. On servers without a GPU driver, Chrome may start but crash on any page load without `--disable-gpu`.

### 2. CloudMusic Login Cookies Don't Transfer
The `cloud_music/src/cloud_music_mcp/storage/cookies.json` file from the Windows desktop **does** contain valid NetEase Cloud Music login cookies. Copy it alongside the source code. If it's missing or expired, the user needs to re-login via QR code.

### 3. Cloud Music's pyncm Git URL
The `pyncm` package must be installed from GitHub, not PyPI:
```bash
pip install "pyncm @ git+https://github.com/Code-MonkeyZhang/pyncm.git"
```
The PyPI version is outdated and incompatible with NetEase's current API.

### 4. logrotate Not Configured
systemd with `StandardOutput=append:/var/log/mcp/*.log` grows logs indefinitely. For production, either:
- Set up `logrotate` for `/var/log/mcp/*.log`
- Or use systemd's `StandardOutput=journal` instead of direct file append

### 5. SO_REUSEADDR on Linux
Unlike Windows, Linux sockets by default do NOT allow `SO_REUSEADDR` for TCP servers. If a service crashes and restarts before the kernel releases the port, it gets `Address already in use`. Add to the server script:
```python
import socket
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
# Some servers also need SO_REUSEPORT on newer kernels:
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
```
Many stdlib `socketserver` implementations already set `allow_reuse_address = True` or `SO_REUSEADDR` by default. Verify if the particular server needs explicit handling.

### 6. Python 3.14 vs 3.11 on Cloud
The desktop uses Python 3.14 (custom build). The cloud server will have Python 3.11 from Ubuntu 22.04's apt. This doesn't matter for stdlib services (all Python 3.x compatible), but for CloudMusic's venv, both Python 3.11 and 3.12 work fine.

## Verification Flow (Post-Deployment)

```bash
# Step 1: Check systemd status for all services
systemctl status emotion-mcp web-mcp search-mcp desire-mcp firecrawl-mcp unified-gateway cloudmusic-mcp chrome-cdp chrome-bridge

# Step 2: Run healthcheck
bash /opt/mcp-cloud/healthcheck.sh
# Expected: 8 ok / 0 failed (Chrome CDP port 9223 responds to HTTP)

# Step 3: Test a tool call on each service
curl -s -X POST http://127.0.0.1:8934/ \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' | python3 -m json.tool | head -5

# Step 4: Verify from phone browser
# Open http://<cloud-public-ip>:8934/ in phone browser
# Should return 405 or a valid response (not connection refused)
```
