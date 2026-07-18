#!/usr/bin/env python3
"""
Cloud Music MCP — 独立 HTTP 服务器
使用 auth.py 和 api.py 直接提供工具，不依赖 FastMCP v3
Port 8931
"""
import sys, os, json, time, socketserver, logging, subprocess, signal, socket
from http.server import BaseHTTPRequestHandler
from pathlib import Path

# Clean path
sys.path = [p for p in sys.path if "hermes-agent" not in p]
sys.path_importer_cache.clear()

PORT = 8931
SRC = Path(__file__).parent / "src"
LOG_FILE = Path("/var/log/mcp/cloudmusic-mcp.log") if os.name != "nt" else Path.home() / "AppData/Local/hermes/logs/cloudmusic-mcp.log"
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(str(LOG_FILE), encoding="utf-8"), logging.StreamHandler(sys.stderr)])
logger = logging.getLogger("cloudmusic-mcp")

sys.path.insert(0, str(SRC))
os.chdir(str(SRC))

from cloud_music_mcp.auth import check_login_status, login_via_qrcode
from cloud_music_mcp.api import (
    get_daily_recommendations, get_user_playlists, search,
    get_playlist_detail, create_playlist, add_to_playlist,
    get_album_info, get_artist_info, get_my_subscriptions
)

CK = check_login_status()
logger.info(f"Login status: {CK}")

TOOLS = [
    {"name":"cloud_music_login","description":"扫码登录网易云音乐","inputSchema":{"type":"object","properties":{}}},
    {"name":"cloud_music_status","description":"查看登录状态和用户信息","inputSchema":{"type":"object","properties":{}}},
    {"name":"cloud_music_get_daily_recommend","description":"获取每日推荐歌曲","inputSchema":{"type":"object","properties":{}}},
    {"name":"cloud_music_my_playlists","description":"获取用户的歌单列表","inputSchema":{"type":"object","properties":{}}},
    {"name":"cloud_music_playlist_detail","description":"获取歌单详情","inputSchema":{"type":"object","properties":{"playlist_id":{"type":"string"}},"required":["playlist_id"]}},
    {"name":"cloud_music_create_playlist","description":"创建新歌单","inputSchema":{"type":"object","properties":{"name":{"type":"string"},"privacy":{"type":"boolean","default":False}},"required":["name"]}},
    {"name":"cloud_music_add_to_playlist","description":"批量添加歌曲到歌单","inputSchema":{"type":"object","properties":{"playlist_id":{"type":"string"},"track_ids":{"type":"array","items":{"type":"string"}}},"required":["playlist_id","track_ids"]}},
    {"name":"cloud_music_search","description":"搜索歌曲/专辑/歌手","inputSchema":{"type":"object","properties":{"keyword":{"type":"string"},"category":{"type":"string","default":"song"}},"required":["keyword"]}},
    {"name":"cloud_music_album_info","description":"获取专辑详情","inputSchema":{"type":"object","properties":{"album_id":{"type":"string"}},"required":["album_id"]}},
    {"name":"cloud_music_artist_info","description":"获取歌手信息","inputSchema":{"type":"object","properties":{"artist_id":{"type":"string"}},"required":["artist_id"]}},
    {"name":"cloud_music_my_subscriptions","description":"获取收藏的歌手/专辑","inputSchema":{"type":"object","properties":{"category":{"type":"string","default":"artists"}}}},
]

def exec_tool(name, args):
    try:
        if name == "cloud_music_login":
            r = login_via_qrcode()
            return json.dumps(r, ensure_ascii=False)
        if name == "cloud_music_status":
            s = check_login_status()
            if s["logged_in"]: return json.dumps({"status":"已登录","user":s["nickname"]}, ensure_ascii=False)
            else: return json.dumps({"status":"未登录"}, ensure_ascii=False)
        if name == "cloud_music_get_daily_recommend":
            r = get_daily_recommendations()
            return json.dumps(r, ensure_ascii=False)
        if name == "cloud_music_my_playlists":
            r = get_user_playlists()
            return json.dumps(r, ensure_ascii=False)
        if name == "cloud_music_playlist_detail":
            r = get_playlist_detail(args["playlist_id"])
            return json.dumps(r, ensure_ascii=False)
        if name == "cloud_music_create_playlist":
            r = create_playlist(args["name"], args.get("privacy",False))
            return json.dumps(r, ensure_ascii=False)
        if name == "cloud_music_add_to_playlist":
            r = add_to_playlist(args["playlist_id"], args["track_ids"])
            return json.dumps(r, ensure_ascii=False)
        if name == "cloud_music_search":
            r = search(args["keyword"], args.get("category","song"))
            return json.dumps(r, ensure_ascii=False)
        if name == "cloud_music_album_info":
            r = get_album_info(args["album_id"])
            return json.dumps(r, ensure_ascii=False)
        if name == "cloud_music_artist_info":
            r = get_artist_info(args["artist_id"])
            return json.dumps(r, ensure_ascii=False)
        if name == "cloud_music_my_subscriptions":
            r = get_my_subscriptions(args.get("category","artists"))
            return json.dumps(r, ensure_ascii=False)
        return None
    except Exception as e:
        import traceback
        return json.dumps({"error":str(e),"traceback":traceback.format_exc()}, ensure_ascii=False)

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length",0)))
        try: req = json.loads(body.decode())
        except: self._json(400,{"error":"Invalid JSON"}); return
        m, rid = req.get("method",""), req.get("id")
        if m == "initialize":
            self._json(200,{"jsonrpc":"2.0","id":rid,"result":{"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"Cloud Music MCP","version":"1.0.0"}}})
        elif m == "notifications/initialized":
            self._json(200,{"jsonrpc":"2.0"})
        elif m == "tools/list":
            self._json(200,{"jsonrpc":"2.0","id":rid,"result":{"tools":TOOLS}})
        elif m == "tools/call":
            p = req.get("params",{}); r = exec_tool(p.get("name",""), p.get("arguments",{}))
            if r: self._json(200,{"jsonrpc":"2.0","id":rid,"result":{"content":[{"type":"text","text":r}]}})
            else: self._json(200,{"jsonrpc":"2.0","id":rid,"error":{"code":-32602,"message":"Unknown tool"}})
        else: self._json(200,{"jsonrpc":"2.0","id":rid,"error":{"code":-32601,"message":f"Unknown: {m}"}})
    def do_GET(self):
        if "/health" in self.path: self._json(200,{"status":"ok","pid":os.getpid(),"service":"Cloud Music MCP","tools":len(TOOLS)})
        else: self._json(404,{"error":"Not Found"})
    def do_OPTIONS(self):
        self.send_response(204);self.send_header("Access-Control-Allow-Origin","*")
        self.send_header("Access-Control-Allow-Methods","GET,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Headers","Content-Type");self.end_headers()
    def _json(self,s,d):
        b=json.dumps(d,ensure_ascii=False).encode("utf-8")
        self.send_response(s);self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(b)));self.send_header("Access-Control-Allow-Origin","*")
        self.end_headers();self.wfile.write(b)
    def log_message(self,*a): pass
    def log_request(self,*a): pass

class TS(socketserver.ThreadingTCPServer):
    allow_reuse_address=True;allow_reuse_port=True;daemon_threads=True

def main():
    try: import ctypes;ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x00000080)
    except: pass
    server = TS(("0.0.0.0", PORT), Handler)
    lan = "unknown"
    try: s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.connect(("192.168.1.1",80)); lan=s.getsockname()[0]; s.close()
    except: pass
    print(f"\nCloud Music MCP on :{PORT}",flush=True)
    print(f"Kelivo → baseUrl: http://{lan}:{PORT}, type: streamableHttp",flush=True)
    print(f"用户: {CK}\n",flush=True)
    logger.info(f"Started on {PORT}")
    signal.signal(signal.SIGINT,lambda s,f:server.shutdown())
    signal.signal(signal.SIGTERM,lambda s,f:server.shutdown())
    try: server.serve_forever()
    except KeyboardInterrupt: server.shutdown()

if __name__=="__main__": main()
