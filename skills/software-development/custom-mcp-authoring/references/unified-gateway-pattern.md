# Unified Gateway Pattern — Complete Reference

## Overview

A unified gateway that aggregates multiple MCP backends behind a single HTTP endpoint. Routes incoming `tools/call` requests to the correct backend based on tool name prefix.

## Architecture

```
                     ┌──────────────────────────────┐
                     │   Unified Gateway (:8933)     │
                     │                              │
Kelivo ──POST /────▶│  Router:                     │
                     │  ├ emotion_* → in-process    │
                     │  ├ chrome_*  → HTTP :9224    │
                     │  └ (other)   → HTTP :8932    │
                     └──────────────────────────────┘
```

## Files

```
C:\Users\state\hermes-mcp\
├── unified_gateway.py        # Main gateway (Python stdlib, zero deps)
├── mcp_gateway.py            # Computer-control backend (:8932)
├── chrome_mcp_bridge.py      # Chrome bridge backend (:9224)
├── start_mcp_all.bat         # All-in-one startup
└── start_gateway.bat         # Gateway launcher
```

## Full Source: unified_gateway.py

```python
#!/usr/bin/env python3
"""
Unified MCP Gateway v2 — aggregates multiple backends to a single URL.
Backends: emotion(builtin) + computer-control(:8932) + chrome-bridge(:9224)
"""

import sys, os, json, time, threading, signal, socket, logging
import http.server, urllib.request
from pathlib import Path
from urllib.parse import urlparse

UNIFIED_PORT = 8933
COMPUTER_URL = "http://127.0.0.1:8932"
CHROME_URL = "http://127.0.0.1:9224"

# ── Emotion Engine (in-process) ──────────────────────────────────────

class EmotionEngine:
    def __init__(self):
        self.dopamine=0.5; self.serotonin=0.5; self.cortisol=0.3
        self.oxytocin=0.4; self.adrenaline=0.3; self.endorphin=0.4
    def get_temp(self):
        p=self.dopamine*0.4+self.serotonin*0.3+self.endorphin*0.3
        s=self.cortisol*0.5+self.adrenaline*0.3
        i=self.oxytocin*0.5+self.endorphin*0.3+self.dopamine*0.2
        t=p*0.6+(1.0-s)*0.4
        l="温暖" if t>=0.5 else "平和" if t>=0.2 else "中性" if t>=-0.2 else "低落" if t>=-0.5 else "寒冷"
        return {"temperature":round(t,3),"label":l,"pleasure":round(p,3),"intimacy":round(i,3),"stress":round(s,3)}
    def affect(self,t,intensity=0.5):
        e={"praise":{"dopamine":0.12,"serotonin":0.08,"cortisol":-0.05},"care":{"oxytocin":0.15,"serotonin":0.05,"dopamine":0.05},
           "joke":{"dopamine":0.1,"endorphin":0.08},"comfort":{"oxytocin":0.12,"cortisol":-0.08},
           "affection":{"oxytocin":0.2,"dopamine":0.15,"endorphin":0.1},"sad":{"cortisol":0.1,"serotonin":-0.08},
           "greeting":{"dopamine":0.05,"oxytocin":0.03}}
        for k,v in e.get(t,{}).items():
            val=getattr(self,k,None)
            if val is not None: setattr(self,k,max(0.0,min(1.0,val+v*intensity)))

class PersonalityEngine:
    def __init__(self):
        self.directness=0.85; self.analytical_depth=0.85; self.warmth=0.65; self.humor=0.70; self.honesty=0.95
        self.interaction_count=0
    def get_profile(self):
        return {"type":"dynamic_learned","interactions":self.interaction_count,
                "traits":{k:round(getattr(self,k),3) for k in ["directness","analytical_depth","warmth","humor","honesty"]}}
    def observe(self,text=""):
        self.interaction_count+=1
        if "直接" in text: self.directness=min(1.0,self.directness+0.02)
        if "系统" in text or "框架" in text: self.analytical_depth=min(1.0,self.analytical_depth+0.01)

ee=EmotionEngine(); pe=PersonalityEngine()

EMOTION_TOOLS = [
    {"name":"get_emotion_temperature","description":"获取当前情绪温度","inputSchema":{"type":"object","properties":{}}},
    {"name":"affect_emotion","description":"施加情绪影响 (praise/care/joke/comfort/affection/sad/greeting)","inputSchema":{"type":"object","properties":{"interaction_type":{"type":"string"},"intensity":{"type":"number","default":0.5}},"required":["interaction_type"]}},
    {"name":"express_feeling","description":"生成情绪表达","inputSchema":{"type":"object","properties":{"context":{"type":"string"}}}},
    {"name":"get_personality_profile","description":"获取动态人格配置","inputSchema":{"type":"object","properties":{}}},
    {"name":"get_emotion_insight","description":"获取情绪洞察","inputSchema":{"type":"object","properties":{}}},
    {"name":"set_personality_trait","description":"调整人格特质","inputSchema":{"type":"object","properties":{"trait":{"type":"string"},"value":{"type":"number"}},"required":["trait","value"]}},
    {"name":"observe_user_input","description":"观察用户输入以学习人格","inputSchema":{"type":"object","properties":{"text":{"type":"string"}},"required":["text"]}},
    {"name":"get_emotion_history","description":"获取情绪变化历史","inputSchema":{"type":"object","properties":{}}},
]
EMOTION_NAMES = {t["name"] for t in EMOTION_TOOLS}
CHROME_NAMES = {"chrome_navigate","chrome_get_web_content"}

# ── Backend Proxy ────────────────────────────────────────────────────

def proxy_to(url, request, timeout=30):
    body = json.dumps(request, ensure_ascii=False).encode("utf-8")
    try:
        req = urllib.request.Request(url, data=body,
            headers={"Content-Type":"application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        return {"jsonrpc":"2.0","id":request.get("id"),"error":{"code":-32000,"message":f"{url} unavailable: {e}"}}

def fetch_tools(url):
    resp = proxy_to(url, {"jsonrpc":"2.0","id":"tl","method":"tools/list","params":{}}, timeout=5)
    if "error" in resp: return []
    return resp.get("result",{}).get("tools",[])

# ── HTTP Handler ─────────────────────────────────────────────────────

class Handler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        path = urlparse(self.path).path or self.path
        if path not in ("/","/mcp"):
            self._json(404,{"error":"Not Found"}); return
        body = self.rfile.read(int(self.headers.get("Content-Length",0)))
        try: req = json.loads(body.decode("utf-8"))
        except: self._json(400,{"error":"Invalid JSON"}); return
        method=req.get("method",""); rid=req.get("id")

        if method=="initialize":
            self._json(200,{"jsonrpc":"2.0","id":rid,"result":{
                "protocolVersion":"2024-11-05",
                "capabilities":{"tools":{"listChanged":False}},
                "serverInfo":{"name":"Unified MCP Gateway","version":"2.0.0"}}})
        elif method=="notifications/initialized":
            self._json(200,{"jsonrpc":"2.0"})
        elif method=="tools/list":
            all_tools=list(EMOTION_TOOLS)
            for u in (COMPUTER_URL+"/", CHROME_URL+"/"):
                for t in fetch_tools(u):
                    if t["name"] not in EMOTION_NAMES:
                        all_tools.append(t)
            self._json(200,{"jsonrpc":"2.0","id":rid,"result":{"tools":all_tools}})
        elif method=="tools/call":
            p=req.get("params",{}); name=p.get("name",""); args=p.get("arguments",{})
            if name in EMOTION_NAMES:
                result=handle_emotion(name,args)
                self._json(200,{"jsonrpc":"2.0","id":rid,"result":{"content":[{"type":"text","text":result}]}})
            elif name in CHROME_NAMES:
                self._json(200,proxy_to(CHROME_URL+"/",req))
            else:
                self._json(200,proxy_to(COMPUTER_URL+"/",req))

    def do_GET(self):
        path=urlparse(self.path).path or self.path
        if path in("/health","/"):
            cc=cb=False
            try: urllib.request.urlopen(COMPUTER_URL+"/health",timeout=2); cc=True
            except: pass
            try: urllib.request.urlopen(CHROME_URL+"/health",timeout=2); cb=True
            except: pass
            self._json(200,{"status":"ok","port":UNIFIED_PORT,
                "backends":{"computer":cc,"chrome":cb,"emotion":True}})
        else: self._json(404,{"error":"Not Found"})

    def _json(self,status,data):
        b=json.dumps(data,ensure_ascii=False).encode("utf-8")
        self.send_response(status); self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(b)))
        self.send_header("Access-Control-Allow-Origin","*")
        self.end_headers(); self.wfile.write(b)

# ── Main ─────────────────────────────────────────────────────────────

if __name__=="__main__":
    s=http.server.ThreadingHTTPServer(("0.0.0.0",UNIFIED_PORT),Handler)
    s.allow_reuse_address=True; s.daemon_threads=True
    print(f"Unified Gateway on :{UNIFIED_PORT}",flush=True)
    s.serve_forever()
```

## Tool Routing Table

| Tool name prefix | Backend | Transport |
|------------------|---------|-----------|
| `get_emotion_*` / `affect_*` / `express_*` / `set_personality_*` / `observe_*` / `get_personality_profile` / `get_emotion_*` | Emotion Engine | In-process |
| `chrome_*` | Chrome Bridge (:9224) | HTTP proxy |
| All others | Computer-Control (:8932) | HTTP proxy |

## Backend Requirements

Each backend must:
1. Be running before the unified gateway starts (or be auto-restarting)
2. Accept MCP JSON-RPC over HTTP POST at root `/`
3. Implement `initialize`, `tools/list`, `tools/call`

## Health Monitoring

The unified gateway provides `GET /health` showing per-backend liveness:
```json
{"backends": {"computer": true, "chrome": true, "emotion": true}}
```

If a backend is down, the health endpoint reports it. The gateway still starts — missing backends simply don't contribute tools.
