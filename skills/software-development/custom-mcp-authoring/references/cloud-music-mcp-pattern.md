# NetEase Cloud Music MCP (cloud-music-mcp)

Deploy [Code-MonkeyZhang/cloud-music-mcp](https://github.com/Code-MonkeyZhang/cloud-music-mcp) for AI agents to search, play, and manage NetEase Cloud Music playlists.

## Key Facts

- **Deps**: `fastmcp`, `pyncm` (custom git fork), `qrcode`, `Pillow`
- **Python**: 3.10+ (tested with 3.11 via uv)
- **Transport**: FastMCP v3.x `streamable-http` (NOT mcp SDK's FastMCP — separate package)
- **Login**: QR code scan via phone app, cookies persisted to `cookies.json`

## QR Login Flow

```python
from pyncm import apis

# 1. Get QR key
result = apis.login.LoginQrcodeUnikey(1)
uuid = result["unikey"]

# 2. Generate URL → QR image → display
qr_content = f"https://music.163.com/login?codekey={uuid}"

# 3. Poll
for _ in range(60):
    result = apis.login.LoginQrcodeCheck(uuid)
    code = result["code"]
    if code == 803:  # Scanned & confirmed
        save_session()  # Persist cookies
        break
    time.sleep(2)
```

## HTTP MCP Deployment (FastMCP v3.x)

The project's FastMCP v3.x uses a DIFFERENT package from the `mcp` SDK's FastMCP. Run with:

```python
from fastmcp import FastMCP
mcp = FastMCP("Cloud-Music-MCP")
# ... define tools ...
mcp.run(transport="streamable-http", host="0.0.0.0", port=8931)
```

Note: `fastmcp` (PyPI) is a standalone package. The `mcp` SDK also has a `FastMCP` class but in a different namespace (`mcp.server.fastmcp.FastMCP`). They are NOT compatible.

## uv Venv Required

System Python 3.14 inherits Hermes' broken PYTHONPATH (pydantic-core mismatch). Always use uv:

```bash
cd cloud-music-mcp
uv venv                           # Creates .venv with Python 3.11
uv pip install -e .               # Install from pyproject.toml
./.venv/Scripts/python.exe -c "from pyncm import apis"  # Verify
```

## Kelivo Compatibility Issue (Critical)

FastMCP v3's `streamable-http` transport **does not work with Kelivo**. Kelivo sends bare POST to `baseUrl` without session management, but FastMCP v3 requires:
- Session ID header
- `Accept: application/json, text/event-stream`
- Endpoint `/mcp`, not `/`

**Fix**: Write a standalone stdlib MCP server that bypasses FastMCP entirely. Implement the same tool functions from `api.py` and `auth.py` via a bare `ThreadingHTTPServer`:

```python
from cloud_music_mcp.auth import check_login_status, login_via_qrcode
from cloud_music_mcp.api import search, get_user_playlists, ...

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        # Handle JSON-RPC directly: initialize, tools/list, tools/call
        # No session, no special headers, works with Kelivo
```

Mount the `cloud_music_mcp` package path in sys.path, then import `auth` and `api` directly without loading the `__init__.py` (which imports fastmcp). Use `importlib.util.spec_from_file_location` to load only the auth/api modules.

## Stdlib Standalone Server

The `run_standalone.py` approach is preferred over FastMCP v3 for Kelivo deployment:

```bash
# Start via uv venv
cd cloud-music-mcp
./.venv/Scripts/python.exe run_standalone.py
```

This gives you all 11 tools on `:8931`, POST to `/` (root), no session management needed, no Accept header required. Kelivo config:

```json
{
  "baseUrl": "http://192.168.1.88:8931",
  "type": "streamableHttp"
}
```

## Pitfalls

- **fastmcp vs mcp SDK**: Two different packages named "FastMCP". fastmcp v3+ (standalone) vs mcp.server.fastmcp (SDK). They have different APIs.
- **pyncm fork**: `pyncm@ git+https://github.com/Code-MonkeyZhang/pyncm.git@26fda90ba...` — the official PyPI pyncm may not work. Use the exact commit.
- **Pillow import crash**: Clean sys.path of Hermes agent venv before importing PIL. The Hermes venv has a broken PIL for Python 3.11 that crashes on 3.14.
- **stderr silenced**: `main.py` redirects `sys.stderr = open(os.devnull, "w")` — debugging requires removing this line.
- **Session dir**: Script creates `storage/` dir next to itself. Must be writable.
- **Login timeout**: Default 120s (60 × 2s). User must scan within window.
