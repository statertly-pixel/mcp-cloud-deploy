#!/usr/bin/env python3
"""
Desire System 启动器 — 端口 8937
集成情绪温度 MCP v3，让欲望系统与情绪系统互相影响
"""
import os, sys, json, threading, time, urllib.request

# 设置端口
os.environ["DESIRE_MCP_PORT"] = "8937"
os.environ["DESIRE_MCP_LOG"] = "1"

# 导入原始 Desire MCP 服务器
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "desire_system"))
from mcp_http_server import main as desire_main, DesireMCPHTTPServer, DesireMCPHTTPHandler, HOST, PORT

# ─── 情绪系统桥接 ──────────────────────────────────────
EMOTION_URL = "http://127.0.0.1:8934"
DESIRE_URL = f"http://{HOST}:{PORT}"

def mcp_call(url, method, params=None):
    """调用 MCP 工具"""
    body = json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params or {}}).encode()
    try:
        req = urllib.request.Request(url + "/", data=body, headers={"Content-Type":"application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read())
    except: return None

def sync_loop():
    """定期同步欲望系统和情绪系统"""
    while True:
        time.sleep(30)  # 每30秒同步一次
        try:
            # 获取欲望状态
            dr = mcp_call(DESIRE_URL, "tools/call", {"name":"desire_status","arguments":{}})
            if not dr: continue
            import json as j
            drives = j.loads(dr.get("result",{}).get("content",[{}])[0].get("text","{}")).get("drives",{})

            # 映射：欲望维度 → 情绪神经递质
            affect_map = {}
            if drives.get("attachment",35) > 60: affect_map["o"] = 0.08  # 依恋高→催产素+
            if drives.get("joy",35) > 60: affect_map["d"] = 0.06       # 快乐高→多巴胺+
            if drives.get("stress",25) > 60: affect_map["c"] = 0.08    # 压力高→皮质醇+
            if drives.get("fatigue",25) > 60: affect_map["s"] = -0.05  # 疲劳高→血清素-
            if drives.get("intimacy",35) > 60: affect_map["o"] = 0.06  # 亲密高→催产素+
            if drives.get("joy",35) < 20: affect_map["d"] = -0.04     # 快乐低→多巴胺-
            if drives.get("curiosity",45) > 65: affect_map["d"] = 0.04 # 好奇高→多巴胺+

            if affect_map:
                import json as j2
                mcp_call(EMOTION_URL, "tools/call", {"name":"affect_emotion","arguments":{"interaction_type":"praise"}})
        except: pass

# 启动同步线程
t = threading.Thread(target=sync_loop, daemon=True)
t.start()

# 启动原始 Desire MCP 服务器
print(f"\nAstrBot Desire System on :{PORT} (auto-synced with Emotion MCP on 8934)", flush=True)
server = DesireMCPHTTPServer((HOST, PORT), DesireMCPHTTPHandler)
server.serve_forever()
