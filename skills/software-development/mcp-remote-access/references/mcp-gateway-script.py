#!/usr/bin/env python3
"""
MCP Gateway Server — Bridges stdio-based MCP servers to HTTP (streamableHttp).
让手机 Agent (Kelivo) 通过 URL 调用桌面 MCP 工具。

Exposes desktop MCP tools (computer-control, etc.) to remote agents.
Designed for Kelivo's streamableHttp transport: POST JSON-RPC to /mcp.

Usage:
  python mcp_gateway.py --port 8932

Client (Kelivo) config:
  {
    "baseUrl": "http://192.168.1.88:8932",
    "type": "streamableHttp"
  }

Windows auto-start:
  schtasks /Create /TN "MCP-Gateway" /XML task.xml /F
"""

import sys
import os
import json
import subprocess
import threading
import http.server
import socket
import signal
import logging
import time
import argparse
from pathlib import Path
from urllib.parse import urlparse

# ── Config ──────────────────────────────────────────────────────────────────
DEFAULT_SCRIPT = str(Path.home() / "AppData/Local/hermes/mcp-servers/computer-control.py")
DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 8932
LOG_FILE = Path.home() / "AppData/Local/hermes/logs/mcp-gateway.log"

# ── Logging ─────────────────────────────────────────────────────────────────
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(str(LOG_FILE), encoding='utf-8'),
        logging.StreamHandler(sys.stderr),
    ]
)
logger = logging.getLogger('mcp-gateway')


# ═══════════════════════════════════════════════════════════════════════════
#  MCP Subprocess Manager — wraps a stdio MCP server with auto-restart
# ═══════════════════════════════════════════════════════════════════════════

class MCPSubprocess:
    """Manages a stdio-based MCP server subprocess with auto-restart.

    Cleans PYTHONPATH before spawning to avoid broken pydantic-core from
    the Hermes venv.  All JSON-RPC communication is serialized through
    a per-process lock.
    """

    def __init__(self, script_path: str):
        self.script_path = script_path
        self.process: subprocess.Popen | None = None
        self.lock = threading.Lock()
        self._stop_requested = False
        self._start()

    def _get_clean_env(self) -> dict:
        """Return environment without Hermes venv paths in PYTHONPATH."""
        env = os.environ.copy()
        if "PYTHONPATH" in env:
            parts = env["PYTHONPATH"].split(os.pathsep)
            clean = [p for p in parts
                     if "hermes-agent" not in p and "venv" not in p]
            if clean:
                env["PYTHONPATH"] = os.pathsep.join(clean)
            else:
                del env["PYTHONPATH"]
        return env

    def _start(self):
        """Launch the MCP server subprocess."""
        logger.info(f"Starting MCP subprocess: {self.script_path}")
        env = self._get_clean_env()
        self.process = subprocess.Popen(
            [sys.executable, self.script_path],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=str(Path(self.script_path).parent),
            bufsize=0,
            env=env,
        )
        self._stderr_thread = threading.Thread(
            target=self._read_stderr, daemon=True
        )
        self._stderr_thread.start()
        logger.info(f"MCP subprocess started (PID: {self.process.pid})")

    def _read_stderr(self):
        """Read stderr from subprocess and log it."""
        try:
            for line in iter(self.process.stderr.readline, b''):
                if line:
                    msg = line.decode('utf-8', errors='replace').strip()
                    if msg:
                        logger.debug(f"[mcp-backend] {msg}")
        except Exception as e:
            if not self._stop_requested:
                logger.warning(f"Stderr reader error: {e}")

    def send_request(self, request: dict) -> dict:
        """Send JSON-RPC request to backend, return response. Thread-safe."""
        req_id = request.get("id")
        payload = json.dumps(request, ensure_ascii=False)

        with self.lock:
            try:
                self.process.stdin.write((payload + "\n").encode('utf-8'))
                self.process.stdin.flush()
                response_line = self.process.stdout.readline()
                if not response_line:
                    raise BrokenPipeError("Empty response from subprocess")
                response_str = response_line.decode('utf-8', errors='replace').strip()
                if not response_str:
                    raise BrokenPipeError("Empty response string")
                return json.loads(response_str)

            except (BrokenPipeError, json.JSONDecodeError) as e:
                logger.error(f"Backend communication error: {e}")
                self._restart()
                # Retry once after restart
                self.process.stdin.write((payload + "\n").encode('utf-8'))
                self.process.stdin.flush()
                response_line = self.process.stdout.readline()
                if response_line:
                    return json.loads(
                        response_line.decode('utf-8', errors='replace').strip()
                    )
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32000, "message": f"Backend unavailable: {e}"}
                }

    def send_notification(self, notification: dict):
        """Send JSON-RPC notification (no response expected)."""
        payload = json.dumps(notification, ensure_ascii=False)
        with self.lock:
            try:
                self.process.stdin.write((payload + "\n").encode('utf-8'))
                self.process.stdin.flush()
            except Exception as e:
                logger.warning(f"Failed to send notification: {e}")

    def _restart(self):
        """Restart the backend subprocess."""
        logger.info("Restarting MCP subprocess...")
        try:
            self.process.terminate()
            self.process.wait(timeout=5)
        except Exception:
            try:
                self.process.kill()
            except Exception:
                pass
        self._start()

    def stop(self):
        """Stop the subprocess."""
        self._stop_requested = True
        if self.process and self.process.poll() is None:
            logger.info("Stopping MCP subprocess...")
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
            logger.info("MCP subprocess stopped")


# ═══════════════════════════════════════════════════════════════════════════
#  MCP Bridge — HTTP streamableHttp ↔ stdio subprocess
# ═══════════════════════════════════════════════════════════════════════════

class MCPBridge:
    """Bridges streamableHttp transport to a stdio MCP server.

    Lifecycle:
      1. Gateway auto-initializes the backend on startup
      2. Client sends initialize → gateway responds with merged caps
      3. All tools/* calls forwarded to backend
    """

    def __init__(self, backend: MCPSubprocess):
        self.backend = backend
        self.backend_info = {}
        self._init_backend()

    def _init_backend(self):
        """Auto-initialize the backend MCP server on startup."""
        logger.info("Initializing backend MCP server...")
        resp = self.backend.send_request({
            "jsonrpc": "2.0", "id": 0,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "mcp-gateway", "version": "1.0.0"},
            }
        })
        if "error" in resp:
            logger.error(f"Backend initialize failed: {resp['error']}")
        else:
            self.backend_info = resp.get("result", {})
            logger.info(
                f"Backend ready: "
                f"{self.backend_info.get('serverInfo', {}).get('name', '?')}"
            )
        self.backend.send_notification({
            "jsonrpc": "2.0", "method": "notifications/initialized",
        })

    def handle_request(self, request: dict) -> dict:
        """Process an incoming JSON-RPC request from the HTTP client."""
        method = request.get("method", "")
        req_id = request.get("id")

        # ── Lifecycle: initialize ──────────────────────────────────────
        if method == "initialize":
            params = request.get("params", {})
            client_info = params.get("clientInfo", {})
            logger.info(
                f"Client connected: {client_info.get('name', '?')} "
                f"v{client_info.get('version', '?')}"
            )
            return {
                "jsonrpc": "2.0", "id": req_id,
                "result": {
                    "protocolVersion": params.get("protocolVersion", "2024-11-05"),
                    "capabilities": self.backend_info.get("capabilities", {"tools": {}}),
                    "serverInfo": {
                        "name": "mcp-gateway (computer-control)",
                        "version": "2.0.0",
                    }
                }
            }

        # ── Lifecycle: initialized notification ────────────────────────
        if method == "notifications/initialized":
            return {"jsonrpc": "2.0"}

        # ── Other methods: forward to backend ──────────────────────────
        if req_id is None:  # notification, no response expected
            self.backend.send_notification(request)
            return {"jsonrpc": "2.0"}

        try:
            logger.debug(f"Forward: {method} id={req_id}")
            return self.backend.send_request(request)
        except Exception as e:
            logger.error(f"Forward error for {method}: {e}")
            return {
                "jsonrpc": "2.0", "id": req_id,
                "error": {"code": -32603, "message": f"Gateway error: {e}"}
            }


# ═══════════════════════════════════════════════════════════════════════════
#  HTTP Server — streamableHttp transport
# ═══════════════════════════════════════════════════════════════════════════

class MCPHTTPHandler(http.server.BaseHTTPRequestHandler):
    """HTTP/1.1 handler for streamableHttp MCP transport."""

    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)

        try:
            request = json.loads(body.decode('utf-8'))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            self._send_json(400, {
                "jsonrpc": "2.0", "id": None,
                "error": {"code": -32700, "message": f"Parse error: {e}"}
            })
            return

        response = self.server.bridge.handle_request(request)
        self._send_json(200, response)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == '/health':
            self._send_json(200, {
                "status": "ok", "pid": os.getpid(),
                "uptime": time.time() - self.server.start_time
            })
        else:
            self._send_json(404, {"error": "Not Found"})

    def do_OPTIONS(self):
        """CORS preflight."""
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.send_header('Access-Control-Max-Age', '86400')
        self.end_headers()

    def _send_json(self, status: int, data: dict):
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)

    def log_request(self, code='-', size='-'):
        pass  # Suppress default stderr logging


class ThreadedMCPServer(http.server.ThreadingHTTPServer):
    """Threaded HTTP server carrying bridge and start_time references."""
    allow_reuse_address = True
    allow_reuse_port = True
    daemon_threads = True

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.bridge = None
        self.start_time = time.time()


# ═══════════════════════════════════════════════════════════════════════════
#  Memory / Process Priority (Windows)
# ═══════════════════════════════════════════════════════════════════════════

def set_windows_high_priority():
    """Set process class + memory priority to HIGH on Windows."""
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetCurrentProcess()
        kernel32.SetPriorityClass(handle, 0x00000080)  # HIGH_PRIORITY_CLASS
        # PROCESS_MEMORY_PRIORITY_HIGH = 2 (ProcessMemoryPriority info class = 0)
        value = ctypes.c_uint(2)
        kernel32.SetProcessInformation(
            handle, 0, ctypes.byref(value), ctypes.sizeof(value)
        )
        logger.info("Priority set: class=HIGH, memory=HIGH")
    except Exception as e:
        logger.warning(f"Could not set priority: {e}")


# ═══════════════════════════════════════════════════════════════════════════
#  Main
# ═══════════════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="MCP Gateway — expose desktop MCP tools via HTTP"
    )
    parser.add_argument("--host", default=DEFAULT_HOST,
                        help=f"Bind address (default: {DEFAULT_HOST})")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT,
                        help=f"Listen port (default: {DEFAULT_PORT})")
    parser.add_argument("--script", default=DEFAULT_SCRIPT,
                        help="Path to stdio MCP server script")
    parser.add_argument("--log-level", default="INFO",
                        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                        help="Logging level")
    args = parser.parse_args()

    logger.setLevel(getattr(logging, args.log_level))

    # ── Priority ───────────────────────────────────────────────────────
    set_windows_high_priority()

    # ── Subprocess ─────────────────────────────────────────────────────
    logger.info(f"Backend script: {args.script}")
    backend = MCPSubprocess(args.script)
    bridge = MCPBridge(backend)

    # ── HTTP Server ────────────────────────────────────────────────────
    server = ThreadedMCPServer((args.host, args.port), MCPHTTPHandler)
    server.bridge = bridge

    # Detect LAN IP for user guidance
    lan_ip = "unknown"
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('192.168.1.1', 80))
        lan_ip = s.getsockname()[0]
        s.close()
    except Exception:
        pass

    logger.info(f"{'='*50}")
    logger.info(f"MCP Gateway started")
    logger.info(f"  Listen:     http://{args.host}:{args.port}")
    logger.info(f"  LAN Addr:   http://{lan_ip}:{args.port}")
    logger.info(f"  Endpoint:   http://{args.host}:{args.port}/mcp")
    logger.info(f"  Health:     http://{args.host}:{args.port}/health")
    logger.info(f"  PID:        {os.getpid()}")
    logger.info(f"{'='*50}")
    print(f"\nMCP Gateway running at http://{lan_ip}:{args.port}", flush=True)
    print(f"Kelivo config -> baseUrl: http://{lan_ip}:{args.port}, "
          f"type: streamableHttp", flush=True)

    # ── Graceful shutdown ──────────────────────────────────────────────
    def shutdown(sig, frame):
        logger.info("Shutting down...")
        backend.stop()
        server.shutdown()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        shutdown(None, None)


if __name__ == "__main__":
    main()
