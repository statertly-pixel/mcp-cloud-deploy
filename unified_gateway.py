#!/usr/bin/env python3
"""
Unified MCP Gateway v3 — 纯聚合，不代理。
只在 tools/list 时合并工具列表，tools/call 返回重定向提示或直接转发。
客户端实际应该连独立后端。此网关仅做发现和路由说明。
"""

import sys, os, json, time, threading, signal, socket, logging
import http.server, urllib.request
from pathlib import Path
from urllib.parse import urlparse

UNIFIED_PORT = 8933
LOG_FILE = Path("/var/log/mcp/unified-mcp-gateway.log") if os.name!="nt" else Path.home() / "AppData/Local/hermes/logs/unified-mcp-gateway.log"
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(str(LOG_FILE), encoding="utf-8"), logging.StreamHandler(sys.stderr)])
logger = logging.getLogger("unified-mcp")

# ─── Emotion Engine (built-in) ──────────────────────────────────────
class EE:
    def __init__(self):
        self.d=0.5; self.s=0.5; self.c=0.3; self.o=0.4; self.a=0.3; self.e=0.4
    def t(self):
        p=self.d*0.4+self.s*0.3+self.e*0.3; s=self.c*0.5+self.a*0.3; i=self.o*0.5+self.e*0.3+self.d*0.2
        t=p*0.6+(1.0-s)*0.4; l="温暖" if t>=0.5 else "平和" if t>=0.2 else "中性" if t>=-0.2 else "低落" if t>=-0.5 else "寒冷"
        return {"temperature":round(t,3),"label":l}
    def af(self,t,i=0.5):
        e={"praise":{"d":0.12,"s":0.08,"c":-0.05},"care":{"o":0.15,"s":0.05,"d":0.05},
           "joke":{"d":0.1,"e":0.08},"comfort":{"o":0.12,"c":-0.08},
           "affection":{"o":0.2,"d":0.15,"e":0.1},"sad":{"c":0.1,"s":-0.08},
           "greeting":{"d":0.05,"o":0.03}}
        for k,v in e.get(t,{}).items():
            if hasattr(self,k): setattr(self,k,max(0.0,min(1.0,getattr(self,k)+v*i)))

ee=EE()
EMO_TOOLS=[
    {"name":"get_emotion_temperature","description":"获取当前情绪温度","inputSchema":{"type":"object","properties":{}}},
    {"name":"affect_emotion","description":"施加情绪影响","inputSchema":{"type":"object","properties":{"interaction_type":{"type":"string"},"intensity":{"type":"number","default":0.5}},"required":["interaction_type"]}},
    {"name":"express_feeling","description":"生成情绪表达","inputSchema":{"type":"object","properties":{"context":{"type":"string"}}}},
    {"name":"get_emotion_insight","description":"获取情绪洞察","inputSchema":{"type":"object","properties":{}}},
]
EMO_NAMES={t["name"] for t in EMO_TOOLS}

def handle_emo(name,args):
    if name=="get_emotion_temperature": return json.dumps(ee.t(),ensure_ascii=False)
    if name=="affect_emotion": ee.af(args.get("interaction_type",""),float(args.get("intensity",0.5))); return json.dumps(ee.t(),ensure_ascii=False)
    if name=="express_feeling":
        t=ee.t(); ex={"温暖":"心里暖暖的～","平和":"感觉很平静～","中性":"还行吧","低落":"有点低落...","寒冷":"心情不太好..."}
        return json.dumps({"emotion":t["label"],"expression":ex.get(t["label"],"～")},ensure_ascii=False)
    if name=="get_emotion_insight": return json.dumps({"emotion":ee.t()},ensure_ascii=False)
    return None

BACKENDS = {
    "emotion": {"url":"http://127.0.0.1:8934","tools":[],"desc":"22 tools: 情绪温度/人格/伴侣对话"},
    "web": {"url":"http://127.0.0.1:8935","tools":[],"desc":"5 tools: 网页抓取/HTTP请求/文本分析"},
    "search": {"url":"http://127.0.0.1:8936","tools":[],"desc":"4 tools: arXiv/搜索/网页获取"},
    "desire": {"url":"http://127.0.0.1:8937","tools":[],"desc":"4 tools: 欲望系统/情绪同步"},
    "firecrawl": {"url":"http://127.0.0.1:8939","tools":[],"desc":"5 tools: 网页抓取/Markdown/搜索"},
    "chrome-bridge": {"url":"http://127.0.0.1:9224","tools":[],"desc":"2 tools: chrome_navigate, chrome_get_web_content"},
}

def fetch_backend_tools():
    for name, b in BACKENDS.items():
        try:
            body=json.dumps({"jsonrpc":"2.0","id":"tl","method":"tools/list","params":{}}).encode()
            req=urllib.request.Request(b["url"]+"/",data=body,headers={"Content-Type":"application/json"},method="POST")
            with urllib.request.urlopen(req,timeout=5) as r:
                data=json.loads(r.read())
                b["tools"]=data.get("result",{}).get("tools",[])
        except Exception as e:
            logger.warning(f"{name} tools/list: {e}")
            b["tools"]=[]

class Handler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        p=urlparse(self.path).path or self.path
        if p not in ("/","/mcp"): self._json(404,{"error":"Not Found"}); return
        body=self.rfile.read(int(self.headers.get("Content-Length",0)))
        try: req=json.loads(body.decode("utf-8"))
        except: self._json(400,{"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Invalid JSON"}}); return
        m=req.get("method",""); rid=req.get("id")
        if m=="initialize":
            ci=req.get("params",{}).get("clientInfo",{})
            logger.info(f"Client: {ci.get('name','?')} v{ci.get('version','?')}")
            self._json(200,{"jsonrpc":"2.0","id":rid,"result":{"protocolVersion":"2024-11-05","capabilities":{"tools":{"listChanged":False}},"serverInfo":{"name":"Unified MCP Gateway","version":"3.0.0"}}})
        elif m=="notifications/initialized":
            self._json(200,{"jsonrpc":"2.0"})
        elif m=="tools/list":
            fetch_backend_tools()
            all_tools=list(EMO_TOOLS)
            for b in BACKENDS.values(): all_tools+=b["tools"]
            self._json(200,{"jsonrpc":"2.0","id":rid,"result":{"tools":all_tools}})
        elif m=="tools/call":
            p=req.get("params",{}); name=p.get("name",""); args=p.get("arguments",{})
            if name in EMO_NAMES:
                r=handle_emo(name,args)
                self._json(200,{"jsonrpc":"2.0","id":rid,"result":{"content":[{"type":"text","text":r or ""}]}})
            else:
                # Find which backend has this tool and return a hint
                backend_info={}
                for bn,b in BACKENDS.items():
                    if any(t["name"]==name for t in b["tools"]):
                        backend_info={"backend":bn,"url":b["url"]}
                        break
                if backend_info:
                    # Try to proxy the call
                    try:
                        body2=json.dumps(req,ensure_ascii=False).encode()
                        r2=urllib.request.Request(backend_info["url"]+"/",data=body2,headers={"Content-Type":"application/json"},method="POST")
                        with urllib.request.urlopen(r2,timeout=30) as rsp:
                            self._json(200,json.loads(rsp.read()))
                    except Exception as e:
                        self._json(200,{"jsonrpc":"2.0","id":rid,"result":{"content":[{"type":"text","text":f"Backend {backend_info['backend']} unavailable: {e}"}]},"isError":True})
                else:
                    self._json(200,{"jsonrpc":"2.0","id":rid,"error":{"code":-32602,"message":f"Unknown tool: {name}"}})
        else:
            self._json(200,{"jsonrpc":"2.0","id":rid,"error":{"code":-32601,"message":f"Unknown: {m}"}})

    def do_GET(self):
        p=urlparse(self.path).path or self.path
        if p=="/health":
            self._json(200,{"status":"ok","pid":os.getpid(),"port":UNIFIED_PORT,"emotion":"builtin"})
        elif p=="/tools":
            self._json(200,{"hint":"Use POST / with JSON-RPC body. Available endpoints: 8932(computer) 9224(chrome) 8933(unified)"})
        else: self._json(404,{"error":"Not Found"})
    def do_OPTIONS(self):
        self.send_response(204)
        for h in [("Access-Control-Allow-Origin","*"),("Access-Control-Allow-Methods","GET,POST,OPTIONS"),("Access-Control-Allow-Headers","Content-Type")]: self.send_header(*h)
        self.end_headers()
    def _json(self,s,d):
        b=json.dumps(d,ensure_ascii=False).encode("utf-8")
        self.send_response(s); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(b))); self.send_header("Access-Control-Allow-Origin","*")
        self.end_headers(); self.wfile.write(b)
    def log_message(self,*a): pass
    def log_request(self,*a): pass

class TS(http.server.ThreadingHTTPServer):
    allow_reuse_address=True; allow_reuse_port=True; daemon_threads=True

def main():
    try:
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x00000080)
    except: pass
    lan="unknown"
    try:
        s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.connect(("192.168.1.1",80)); lan=s.getsockname()[0]; s.close()
    except: pass
    server=TS(("0.0.0.0",UNIFIED_PORT),Handler)
    ph="http://"+lan
    print(f"\n{'='*55}"); print(f"  Unified MCP Gateway v3"); print(f"  Endpoint: {ph}:{UNIFIED_PORT}")
    print(f"  Emotion:  built-in (4 tools)"); print(f"  Computer:  {ph}:8932 (43 tools)"); print(f"  Chrome:    {ph}:9224 (2 tools)")
    print(f"  Kelivo:   baseUrl: {ph}:{UNIFIED_PORT}, type: streamableHttp")
    print(f"{'='*55}\n")
    logger.info(f"Unified MCP Gateway v3 started")
    def sh(sig,fr): logger.info("Shutting down"); server.shutdown(); sys.exit(0)
    signal.signal(signal.SIGINT,sh); signal.signal(signal.SIGTERM,sh)
    try: server.serve_forever()
    except KeyboardInterrupt: sh(None,None)
if __name__=="__main__": main()
