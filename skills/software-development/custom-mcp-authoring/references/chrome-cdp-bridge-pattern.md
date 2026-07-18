# Chrome CDP Bridge — Complete Reference

## Overview

A Python MCP server that connects to Chrome/Chromium via the Chrome DevTools Protocol (CDP) to provide web browsing tools. Enables AI agents to navigate pages and extract content through a real browser, preserving login states.

## Files

```
C:\Users\state\hermes-mcp\
├── chrome_mcp_bridge.py         # Main bridge server (Python stdlib + websocket-client)
├── start_chrome_mcp.bat         # Chrome CDP launcher batch
├── start_chrome_bridge.bat      # Bridge launcher batch
├── test_cdp.py / test_cdp2.py   # CDP diagnostics
```

## Chrome Launch Config

### Flags

| Flag | Purpose |
|------|---------|
| `--remote-debugging-port=9223` | CDP debug port |
| `--remote-allow-origins=*` | **Required** — without this, WS returns 403 |
| `--user-data-dir=<path>` | Isolated profile, doesn't interfere with normal Chrome |
| `--no-first-run` | Skip Chrome welcome |
| `--restore-last-session` | Preserve tabs on restart |

### Windows Batch

```batch
start "" /REALTIME /MIN "Chrome.exe" --remote-debugging-port=9223 --remote-allow-origins=* --user-data-dir="C:\Users\state\hermes-mcp\chrome-profile" --no-first-run --no-default-browser-check --restore-last-session --disable-gpu https://www.baidu.com
```

### GPU Crash Mitigation

Chrome's GPU process can crash on some Windows configurations, taking down CDP with it. Add `--disable-gpu` to prevent this:

```
chrome.exe --remote-debugging-port=9223 ... --disable-gpu
```

This also reduces memory usage (~200MB saved). The browser still renders pages — it uses software compositing instead of GPU acceleration. For a remote-driven browser, the difference is invisible.

## CDPClient Class

### Async Event Problem

CDP sends two types of messages over WebSocket:
1. **Command responses** — have an `"id"` field matching the command ID
2. **Events** — have a `"method"` field but NO `"id"` field (e.g. `Page.frameStartedLoading`, `Runtime.executionContextCreated`)

Without filtering, `ws.recv()` after `send()` may return an event instead of the response. This desynchronizes all subsequent calls.

### Solution: Filter by Message ID

```python
class CDPClient:
    def __init__(self, ws_url: str):
        self.ws = create_connection(ws_url, timeout=10)
        self._msg_id = 0

    def send(self, method: str, params: dict = None) -> dict:
        self._msg_id += 1
        msg_id = self._msg_id
        msg = json.dumps({"id": msg_id, "method": method, "params": params or {}})
        self.ws.send(msg)
        for _ in range(200):
            raw = self.ws.recv()
            resp = json.loads(raw)
            if "id" in resp and resp["id"] == msg_id:
                return resp
            # Event — discard and continue waiting
        raise RuntimeError(f"CDP timeout for {method} (id={msg_id})")

    def evaluate(self, expression: str) -> dict:
        return self.send("Runtime.evaluate", {
            "expression": expression,
            "returnByValue": True,
        })
```

### Response Structure for Runtime.evaluate

```python
resp = cdp.evaluate("document.title")
# {'id': 4, 'result': {
#   'result': {'type': 'string', 'value': 'Hacker News'}
# }}
title = resp.get("result", {}).get("result", {}).get("value", "")
#          ↑ CDP wrapper   ↑ evaluate result   ↑ actual value

resp = cdp.evaluate("1+1")
# {'id': 3, 'result': {
#   'result': {'type': 'number', 'value': 2, 'description': '2'}
# }}
```

The structure is `result.result.value` (two nested `result` keys). Getting this wrong returns empty string silently.

## Navigate + Extract Flow

Use a **single WebSocket connection** for the entire navigate+extract operation:

```python
ws_url = get_active_tab()["webSocketDebuggerUrl"]
cdp = CDPClient(ws_url)
cdp.send("Page.enable")
cdp.send("Runtime.enable")

# Navigate
cdp.send("Page.navigate", {"url": url})

# Wait for load
for _ in range(60):
    time.sleep(0.5)
    ready = cdp.evaluate("document.readyState")
    rs = ready.get("result", {}).get("result", {}).get("value", "")
    if rs == "complete":
        break
time.sleep(0.3)  # extra settle

# Extract metadata
meta_resp = cdp.evaluate("JSON.stringify({title: document.title, url: location.href})")
meta_val = meta_resp.get("result", {}).get("result", {}).get("value", "{}")
meta = json.loads(meta_val)

# Extract content
content_js = """
(function() {
    var el = document.querySelector('article') || document.querySelector('main') || document.body;
    if (!el) return '';
    var clone = el.cloneNode(true);
    ['script','style','nav','footer','header','aside',
     '.ad','.advertisement','.sidebar',
     '[role="navigation"]','[role="banner"]',
     '[aria-hidden="true"]'
    ].forEach(function(sel) {
        clone.querySelectorAll(sel).forEach(function(e) { e.remove(); });
    });
    return (clone.innerText || '').replace(/\\s+/g, ' ').trim().substring(0, 50000);
})();
"""
content_resp = cdp.evaluate(content_js)
text = content_resp.get("result", {}).get("result", {}).get("value", "")

cdp.close()
```

**Do NOT** open separate connections for navigate and extract. The CDP tab may not have the new page state when a fresh WebSocket connects.

## Active Tab Selection

```python
def get_active_tab():
    """Get the first page tab from Chrome's CDP endpoint."""
    import urllib.request, json
    url = f"http://{CDP_HOST}:{CDP_PORT}/json"
    with urllib.request.urlopen(url, timeout=5) as r:
        tabs = json.loads(r.read())
        for tab in tabs:
            if tab.get("type") == "page":
                return tab
        return tabs[0] if tabs else None
```

## MCP Protocol Handler

The bridge implements a raw HTTP server (no FastMCP) that handles MCP JSON-RPC:

```python
class MCPHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        req = json.loads(body)
        method = req.get("method", "")
        req_id = req.get("id")

        if method == "initialize":
            client_info = req.get("params", {}).get("clientInfo", {})
            self._send_json({"jsonrpc": "2.0", "id": req_id, "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "Chrome MCP Bridge", "version": "2.0.0"},
            }})

        elif method == "tools/list":
            self._send_json({"jsonrpc": "2.0", "id": req_id, "result": {
                "tools": [
                    {"name": "chrome_navigate", ...},
                    {"name": "chrome_get_web_content", ...}
                ]
            }})

        elif method == "tools/call":
            params = req.get("params", {})
            result = self._execute_tool(params["name"], params.get("arguments", {}))
            self._send_json({"jsonrpc": "2.0", "id": req_id, "result": {
                "content": [{"type": "text", "text": result}]
            }})
```

## Diagnostic

```bash
# Check CDP connectivity
curl -s http://127.0.0.1:9223/json | python3 -m json.tool

# Test bridge health
curl http://127.0.0.1:9224/health

# List tools
curl -X POST http://127.0.0.1:9224/ -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'

# Navigate
curl -X POST http://127.0.0.1:9224/ -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"chrome_navigate","arguments":{"url":"https://example.com"}}}'

# Get content
curl -X POST http://127.0.0.1:9224/ -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"chrome_get_web_content","arguments":{}}}'
```

## Known Pitfalls

1. **Async events**: CDP sends events between responses. Always filter by message ID.
2. **Nested result**: `Runtime.evaluate` returns `result.result.value` (not `result.value`).
3. **Tab-hopping**: If multiple tabs exist, `get_active_tab()` returns the first page tab. The navigate+extract flow must use the same WS URL.
4. **Chrome not starting**: Ensure Chrome is launched with the correct flags. Missing `--remote-allow-origins=*` is the most common cause of WS connection failures.
5. **Profile conflicts**: Using a separate `--user-data-dir` avoids messing with the user's normal browsing session.
