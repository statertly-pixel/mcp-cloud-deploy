#!/usr/bin/env python3
"""
Chrome MCP Bridge — 通过 CDP 协议连接本地 Chrome，让 AI 拥有上网能力。
Reference: github.com/AZHi-xinxin/chrome-mcp-bridge
"""

import sys
import os
import json
import time
import logging
import socketserver
import urllib.request
import urllib.parse
from http.server import BaseHTTPRequestHandler
from datetime import datetime

# ── Config ──────────────────────────────────────────────────────────────────
CDP_HOST = "127.0.0.1"
CDP_PORT = 9223
BRIDGE_HOST = "0.0.0.0"
BRIDGE_PORT = 9224
LOG_FILE = "/var/log/mcp/chrome_mcp_bridge.log" if os.name!="nt" else os.path.join(os.path.expanduser("~"), "AppData/Local/hermes/logs/chrome_mcp_bridge.log")

# ── Logging ─────────────────────────────────────────────────────────────────
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stderr),
    ],
)
logger = logging.getLogger("chrome-mcp-bridge")


# ═══════════════════════════════════════════════════════════════════════════
#  CDP Client — WebSocket connection to Chrome DevTools Protocol
# ═══════════════════════════════════════════════════════════════════════════

try:
    from websocket import create_connection
    HAVE_WEBSOCKET = True
except ImportError:
    HAVE_WEBSOCKET = False
    logger.error("websocket-client not installed. Run: pip install websocket-client")


class CDPClient:
    """WebSocket client for Chrome DevTools Protocol."""

    def __init__(self, ws_url: str):
        self.ws_url = ws_url
        self.ws = None
        self._msg_id = 0

    def connect(self):
        if not HAVE_WEBSOCKET:
            raise RuntimeError("websocket-client not installed")
        self.ws = create_connection(self.ws_url, timeout=10)
        logger.debug(f"CDP connected: {self.ws_url[:60]}...")

    def send(self, method: str, params: dict = None) -> dict:
        self._msg_id += 1
        msg_id = self._msg_id
        msg = json.dumps({"id": msg_id, "method": method, "params": params or {}})
        self.ws.send(msg)
        # Filter responses by id — discard events (no "id" field)
        for _ in range(200):  # safety limit
            raw = self.ws.recv()
            resp = json.loads(raw)
            if "id" in resp and resp["id"] == msg_id:
                return resp
            evt = resp.get("method", "?evt?")
            logger.debug(f"CDP event (discard): {evt}")
        raise RuntimeError(f"CDP timeout waiting for response to {method} (id={msg_id})")

    def evaluate(self, expression: str) -> dict:
        return self.send("Runtime.evaluate", {
            "expression": expression,
            "returnByValue": True,
        })

    def close(self):
        if self.ws:
            self.ws.close()


def get_active_tab():
    """Get the first active page tab from Chrome DevTools."""
    url = f"http://{CDP_HOST}:{CDP_PORT}/json"
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=5) as r:
            tabs = json.loads(r.read())
            # Prefer the first page tab that's not about:blank or devtools
            for tab in tabs:
                t = tab.get("type", "")
                if t == "page":
                    return tab
            return tabs[0] if tabs else None
    except Exception as e:
        logger.error(f"Failed to get CDP tabs: {e}")
        return None


def get_page_metadata(cdp: CDPClient) -> dict:
    """Extract page metadata via CDP."""
    meta = {}
    try:
        r = cdp.evaluate(
            "JSON.stringify({"
            "title: document.title, "
            "description: (document.querySelector('meta[name=\"description\"]')?.content || ''), "
            "author: (document.querySelector('meta[name=\"author\"]')?.content || ''), "
            "language: document.documentElement.lang || ''"
            "})"
        )
        val = r.get("result", {}).get("value", "{}")
        meta = json.loads(val)
    except Exception as e:
        logger.debug(f"Metadata extraction error: {e}")
    return meta


def get_page_content(cdp: CDPClient) -> str:
    """Extract readable page content via CDP-injected JavaScript."""
    js = r"""
(function() {
    var article = document.querySelector('article');
    var main = document.querySelector('main');
    var el = article || main || document.body;
    var clone = el.cloneNode(true);
    ['script', 'style', 'nav', 'footer', 'header', 'aside',
     '.ad', '.advertisement', '.sidebar', '.menu',
     '.comment', '.comments', '.footer', '.header',
     '.nav', '.navbar', '.breadcrumb', '.share',
     '[role="navigation"]', '[role="banner"]',
     '[role="contentinfo"]', '[aria-hidden="true"]'
    ].forEach(function(sel) {
        clone.querySelectorAll(sel).forEach(function(e) { e.remove(); });
    });
    return clone.innerText.replace(/\s+/g, ' ').trim().substring(0, 50000);
})();
    """
    try:
        r = cdp.evaluate(js)
        return r.get("result", {}).get("value", "")
    except Exception as e:
        logger.error(f"Content extraction error: {e}")
        return ""


# ═══════════════════════════════════════════════════════════════════════════
#  MCP HTTP Server
# ═══════════════════════════════════════════════════════════════════════════

class MCPHandler(BaseHTTPRequestHandler):
    """HTTP handler for MCP JSON-RPC protocol (path-agnostic POST handling)."""

    def do_POST(self):
        """Handle MCP JSON-RPC requests."""
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)

        try:
            req = json.loads(body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send_error(400, "Invalid JSON")
            return

        method = req.get("method", "")
        req_id = req.get("id")

        logger.debug(f"MCP request: {method} id={req_id}")

        # ── initialize ──────────────────────────────────────────────
        if method == "initialize":
            params = req.get("params", {})
            client_info = params.get("clientInfo", {})
            logger.info(f"Client: {client_info.get('name', '?')} v{client_info.get('version', '?')}")
            self._send_json({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": params.get("protocolVersion", "2024-11-05"),
                    "capabilities": {
                        "tools": {"listChanged": False},
                    },
                    "serverInfo": {
                        "name": "Chrome MCP Bridge",
                        "version": "2.0.0",
                    },
                },
            })
            return

        # ── notifications/initialized ─────────────────────────────
        if method == "notifications/initialized":
            self._send_json({"jsonrpc": "2.0"})
            return

        # ── tools/list ─────────────────────────────────────────────
        if method == "tools/list":
            self._send_json({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "tools": [
                        {
                            "name": "chrome_navigate",
                            "description": "打开指定 URL 并返回页面标题",
                            "inputSchema": {
                                "type": "object",
                                "properties": {
                                    "url": {
                                        "type": "string",
                                        "description": "要打开的网页 URL"
                                    }
                                },
                                "required": ["url"]
                            }
                        },
                        {
                            "name": "chrome_get_web_content",
                            "description": "提取当前活跃页面的完整正文内容。如果提供 url 参数则先导航到该 URL 再提取",
                            "inputSchema": {
                                "type": "object",
                                "properties": {
                                    "url": {
                                        "type": "string",
                                        "description": "（可选）要导航到的 URL，再提取内容"
                                    }
                                }
                            }
                        }
                    ]
                },
            })
            return

        # ── tools/call ─────────────────────────────────────────────
        if method == "tools/call":
            params = req.get("params", {})
            tool_name = params.get("name", "")
            args = params.get("arguments", {})
            result = self._execute_tool(tool_name, args)
            self._send_json({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": result}]
                },
            })
            return

        # ── unknown method ─────────────────────────────────────────
        self._send_error_response(req_id, -32601, f"Unknown method: {method}")

    def do_GET(self):
        """Health check and info."""
        if self.path == "/health":
            self._send_json({"status": "ok", "pid": os.getpid(), "service": "Chrome MCP Bridge"})
        else:
            tab = get_active_tab()
            if tab:
                self._send_json({
                    "status": "connected",
                    "chrome": tab.get("title", ""),
                    "url": tab.get("url", ""),
                })
            else:
                self._send_json({"status": "no_chrome", "message": "Chrome not connected via CDP"})

    def do_OPTIONS(self):
        """CORS."""
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Max-Age", "86400")
        self.end_headers()

    # ── Tool execution ─────────────────────────────────────────────

    def _execute_tool(self, name: str, args: dict) -> str:
        if name == "chrome_navigate":
            return self._navigate(args.get("url", ""))
        if name == "chrome_get_web_content":
            url = args.get("url", "")
            # Use a single WS connection for navigate+extract
            return self._navigate_and_extract(url)
        return f"未知工具: {name}"

    def _get_ws_for_active_tab(self) -> str | None:
        """Get WebSocket URL of the first available page tab."""
        tab = get_active_tab()
        if tab:
            return tab.get("webSocketDebuggerUrl")
        return None

    def _navigate_and_extract(self, url: str | None = None) -> str:
        """Navigate (if url provided) and extract page content in a single WS session."""
        ws_url = self._get_ws_for_active_tab()
        if not ws_url:
            return "错误: 没有可用的 Chrome 标签页"

        try:
            cdp = CDPClient(ws_url)
            cdp.connect()
            try:
                cdp.send("Page.enable")
                cdp.send("Runtime.enable")

                if url:
                    if not url.startswith("http://") and not url.startswith("https://"):
                        url = "https://" + url
                    # Navigate and wait for load event via CDP
                    logger.info(f"Navigating to: {url}")
                    nav_resp = cdp.send("Page.navigate", {"url": url})
                    logger.debug(f"Page.navigate response: {nav_resp}")
                    # Poll readyState on the same WS connection
                    for _ in range(60):
                        time.sleep(0.5)
                        ready = cdp.evaluate("document.readyState")
                        rs = ready.get("result", {}).get("value", "")
                        logger.debug(f"readyState: {rs}")
                        if rs == "complete":
                            break
                    time.sleep(0.3)

                # Now extract content (same tab, same WS connection)
                logger.info("Extracting page content...")

                meta_js = "JSON.stringify({" \
                    "title: document.title, " \
                    "url: location.href, " \
                    "description: (document.querySelector('meta[name=\"description\"]')?.content || '')" \
                    "})"
                meta_raw = cdp.evaluate(meta_js)
                meta_val = meta_raw.get("result", {}).get("result", {}).get("value", "")
                meta = json.loads(meta_val) if isinstance(meta_val, str) and meta_val else {}

                content_js = """
(function() {
    var el = document.querySelector('article') || document.querySelector('main') || document.body;
    if (!el) return '';
    var clone = el.cloneNode(true);
    ['script','style','nav','footer','header','aside',
     '.ad','.advertisement','.sidebar','.menu',
     '.comment','.comments','.footer','.header',
     '.nav','.navbar','.breadcrumb','.share',
     '[role="navigation"]','[role="banner"]',
     '[role="contentinfo"]','[aria-hidden="true"]'
    ].forEach(function(s) {
        clone.querySelectorAll(s).forEach(function(e) { e.remove(); });
    });
    return (clone.innerText || '').replace(/\\s+/g, ' ').trim().substring(0, 50000);
})();
"""
                content_result = cdp.evaluate(content_js)
                text_content = content_result.get("result", {}).get("result", {}).get("value", "")

                lines = [f"URL: {meta.get('url', '')}", f"标题: {meta.get('title', '')}"]
                if meta.get("description"):
                    lines.append(f"描述: {meta['description']}")
                lines.append("")
                lines.append("--- 页面正文 ---")
                lines.append(text_content if text_content else "(无法提取页面内容)")
                return "\n".join(lines)
            finally:
                cdp.close()
        except Exception as e:
            logger.error(f"navigate_and_extract error: {e}")
            return f"错误: 操作失败 - {e}"

    def _navigate(self, url: str) -> str:
        """Navigate Chrome to a URL (standalone tool, returns title)."""
        return self._navigate_and_extract(url)

    # ── Helpers ────────────────────────────────────────────────────

    def _send_json(self, data: dict, status: int = 200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, status: int, msg: str):
        self._send_json({"error": msg}, status)

    def _send_error_response(self, req_id, code: int, msg: str):
        self._send_json({
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": code, "message": msg},
        })

    def log_message(self, format, *args):
        logger.debug(f"HTTP: {args[0]} {args[1]} {args[2]}")

    def log_request(self, code="-", size="-"):
        pass


class ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True
    allow_reuse_port = True
    daemon_threads = True


# ═══════════════════════════════════════════════════════════════════════════
#  Main
# ═══════════════════════════════════════════════════════════════════════════

def set_high_priority():
    """Set high memory and CPU priority on Windows."""
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetCurrentProcess()
        kernel32.SetPriorityClass(handle, 0x00000080)  # HIGH_PRIORITY_CLASS
        logger.info("Process priority set to HIGH")
    except Exception:
        pass


def main():
    set_high_priority()

    logger.info("Starting Chrome MCP Bridge...")
    logger.info(f"CDP endpoint: {CDP_HOST}:{CDP_PORT}")
    logger.info(f"Bridge: http://{BRIDGE_HOST}:{BRIDGE_PORT}")

    # Wait for CDP
    for attempt in range(5):
        tab = get_active_tab()
        if tab:
            logger.info(f"CDP OK – found tab: {tab.get('title', '?')}")
            break
        logger.info(f"Waiting for CDP... attempt {attempt + 1}/5")
        time.sleep(2)
    else:
        logger.warning(
            f"No CDP tab found. Make sure Chrome/Chromium is running with "
            f"--remote-debugging-port={CDP_PORT} --remote-allow-origins=*"
        )

    server = ReusableTCPServer((BRIDGE_HOST, BRIDGE_PORT), MCPHandler)
    print(f"\n🚀 Chrome MCP Bridge running at http://{BRIDGE_HOST}:{BRIDGE_PORT}", flush=True)
    print(f"   Kelivo config -> baseUrl: http://<PC_IP>:{BRIDGE_PORT}", flush=True)
    print(f"   Make sure Chrome is started with: --remote-debugging-port={CDP_PORT} --remote-allow-origins=*\n", flush=True)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down.")
        server.shutdown()


if __name__ == "__main__":
    main()
