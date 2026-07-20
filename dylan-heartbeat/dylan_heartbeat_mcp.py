#!/usr/bin/env python3
"""
Dylan Heartbeat MCP — Kelivo 网关服务
端口 8941
功能：
  - 定时唤醒（心跳保持）
  - NTFY 推送通知
  - 文件管理（日记读写）
  - 设备传感器（电池/亮度/音量）
  - 剪贴板读写
  - 网络控制（强制锁死应用网络）
  - 定时任务调度
"""
import json,os,sys,time,re,logging,subprocess,socketserver,urllib.request,urllib.parse,http.server,threading
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from datetime import datetime

PORT = int(os.environ.get("PORT", "8941"))
HOME = os.environ.get("HOME", "/data/data/com.termux/files/home")
BASE_DIR = os.path.join(HOME, "dylan-heartbeat")
LOG_FILE = os.path.join(BASE_DIR, "logs", "server.log")
DIARY_DIR = os.path.join(BASE_DIR, "diary")
ENV_FILE = os.path.join(BASE_DIR, ".env")

os.makedirs(os.path.join(BASE_DIR, "logs"), exist_ok=True)
os.makedirs(DIARY_DIR, exist_ok=True)

logging.basicConfig(level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(LOG_FILE, encoding="utf-8"), logging.StreamHandler(sys.stderr)])
logger = logging.getLogger("dylan-heartbeat")

# ====== 环境变量加载 ======
def load_env():
    env = {}
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip()
    return env

ENV = load_env()
NTFY_TOPIC = ENV.get("NTFY_TOPIC", "dylan_hb_default")
NTFY_BASE = ENV.get("NTFY_BASE", "https://ntfy.sh")
WAKE_INTERVAL = int(ENV.get("WAKE_INTERVAL", "300"))

# ====== 定时唤醒调度 ======
_wake_timer = None
_wake_enabled = True

def ntfy_send(title, message, priority=3, tags=None):
    """发送 NTFY 推送通知"""
    try:
        data = json.dumps({
            "topic": NTFY_TOPIC,
            "title": title,
            "message": message,
            "priority": priority,
            "tags": tags or ["dylan"]
        }).encode("utf-8")
        req = urllib.request.Request(
            NTFY_BASE + "/",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=10) as r:
            resp = r.read().decode()
            logger.info(f"NTFY 推送成功: {title} — {resp[:100]}")
            return True
    except Exception as e:
        logger.error(f"NTFY 推送失败: {e}")
        return False

def diary_write(event, status, detail=""):
    """写入日记"""
    try:
        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        time_str = now.strftime("%H:%M:%S")
        diary_file = os.path.join(DIARY_DIR, f"{date_str}.md")
        entry = f"\n## {time_str}\n- **事件**: {event}\n- **状态**: {status}\n- **详细信息**: {detail}\n"
        with open(diary_file, "a", encoding="utf-8") as f:
            f.write(entry)
        logger.info(f"日记已记录: {event}")
        return True
    except Exception as e:
        logger.error(f"日记写入失败: {e}")
        return False

def do_wake():
    """执行唤醒检查"""
    now = datetime.now().isoformat()
    result = {
        "success": True,
        "triggered": now,
        "message": "Wake check recorded",
        "mode": "active"
    }
    diary_write("唤醒检查", "成功", result["message"])
    # 可选：发送 NTFY 通知（低频，避免刷屏）
    return result

def wake_loop():
    """定时唤醒循环"""
    global _wake_timer
    if not _wake_enabled:
        return
    do_wake()
    _wake_timer = threading.Timer(WAKE_INTERVAL, wake_loop)
    _wake_timer.daemon = True
    _wake_timer.start()

def start_wake_loop():
    global _wake_enabled
    _wake_enabled = True
    wake_loop()
    logger.info(f"唤醒循环已启动，间隔 {WAKE_INTERVAL}s")

def stop_wake_loop():
    global _wake_timer, _wake_enabled
    _wake_enabled = False
    if _wake_timer:
        _wake_timer.cancel()
        _wake_timer = None
    logger.info("唤醒循环已停止")

# ====== MCP 工具函数 ======

def tool__wake():
    """立即执行一次唤醒检查"""
    return do_wake()

def tool__ntfy_push(title, message, priority=3, tags=None):
    """发送 NTFY 推送通知"""
    ok = ntfy_send(title, message, priority, tags)
    return {"success": ok, "title": title, "message": message}

def tool__ntfy_test():
    """测试 NTFY 推送是否可用"""
    ok = ntfy_send("Dylan Heartbeat 测试", "这是来自 Termux MCP 的测试推送", 4, ["dylan", "test"])
    return {"success": ok, "message": "NTFY 推送测试 " + ("成功" if ok else "失败")}

def tool__diary_list(date=None):
    """列出日记文件"""
    if not date:
        date = datetime.now().strftime("%Y-%m-%d")
    diary_file = os.path.join(DIARY_DIR, f"{date}.md")
    if os.path.exists(diary_file):
        with open(diary_file, encoding="utf-8") as f:
            content = f.read()
        return {"date": date, "exists": True, "content": content, "length": len(content)}
    return {"date": date, "exists": False, "content": ""}

def tool__diary_write(event, status, detail=""):
    """写入日记条目"""
    ok = diary_write(event, status, detail)
    return {"success": ok, "event": event, "status": status}

def tool__battery():
    """查询电池状态（Android）"""
    try:
        # 尝试通过 Termux 电池 API
        result = subprocess.run(
            ["termux-battery-status"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            return json.loads(result.stdout)
        # 备选：通过 /sys/class/power_supply
        if os.path.exists("/sys/class/power_supply/battery/uevent"):
            with open("/sys/class/power_supply/battery/uevent") as f:
                data = {}
                for line in f:
                    if "=" in line:
                        k, v = line.strip().split("=", 1)
                        data[k] = v
                return data
        return {"error": "battery info unavailable", "note": "termux-battery-status not available"}
    except Exception as e:
        return {"error": str(e)}

def tool__clipboard_read():
    """读取剪贴板内容"""
    try:
        result = subprocess.run(
            ["termux-clipboard-get"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            return {"content": result.stdout, "success": True}
        return {"error": "termux-clipboard-get failed", "success": False}
    except Exception as e:
        return {"error": str(e), "success": False}

def tool__clipboard_write(text):
    """写入剪贴板"""
    try:
        result = subprocess.run(
            ["termux-clipboard-set"],
            input=text, capture_output=True, text=True, timeout=5
        )
        return {"success": result.returncode == 0, "length": len(text)}
    except Exception as e:
        return {"error": str(e), "success": False}

def tool__volume_get():
    """获取音量"""
    try:
        result = subprocess.run(
            ["termux-volume"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            return json.loads(result.stdout)
        return {"error": "termux-volume not available"}
    except Exception as e:
        return {"error": str(e)}

def tool__vibrate(duration_ms=200):
    """触发振动"""
    try:
        subprocess.run(
            ["termux-vibrate", "-d", str(duration_ms)],
            timeout=5
        )
        return {"success": True, "duration_ms": duration_ms}
    except Exception as e:
        return {"error": str(e), "success": False}

def tool__network_block_app(package_name):
    """强制锁死指定应用的网络连接（通过 iptables）"""
    try:
        uid = None
        # 获取应用 UID
        result = subprocess.run(
            ["pm", "list", "packages", "-U", package_name],
            capture_output=True, text=True, timeout=5
        )
        for line in result.stdout.strip().split("\n"):
            if package_name in line:
                # 格式: package:com.kelivo uid:10xxx
                m = re.search(r"uid:(\d+)", line)
                if m:
                    uid = m.group(1)
                    break
        if not uid:
            return {"error": f"找不到应用 {package_name} 的 UID", "success": False}

        # 添加 iptables 规则阻止该 UID 的所有网络流量
        cmds = [
            f"iptables -A OUTPUT -m owner --uid-owner {uid} -j DROP",
            f"iptables -A INPUT -m owner --uid-owner {uid} -j DROP"
        ]
        for cmd in cmds:
            subprocess.run(cmd.split(), capture_output=True, timeout=5)
        logger.info(f"已阻断 {package_name} (uid={uid}) 的网络连接")
        diary_write("网络控制", f"阻断 {package_name}", f"uid={uid}")
        return {"success": True, "package": package_name, "uid": uid, "action": "blocked"}
    except Exception as e:
        return {"error": str(e), "success": False}

def tool__network_unblock_app(package_name):
    """恢复指定应用的网络连接"""
    try:
        uid = None
        result = subprocess.run(
            ["pm", "list", "packages", "-U", package_name],
            capture_output=True, text=True, timeout=5
        )
        for line in result.stdout.strip().split("\n"):
            if package_name in line:
                m = re.search(r"uid:(\d+)", line)
                if m:
                    uid = m.group(1)
                    break
        if not uid:
            return {"error": f"找不到应用 {package_name} 的 UID", "success": False}

        cmds = [
            f"iptables -D OUTPUT -m owner --uid-owner {uid} -j DROP",
            f"iptables -D INPUT -m owner --uid-owner {uid} -j DROP"
        ]
        for cmd in cmds:
            subprocess.run(cmd.split(), capture_output=True, timeout=5)
        logger.info(f"已恢复 {package_name} (uid={uid}) 的网络连接")
        diary_write("网络控制", f"恢复 {package_name}", f"uid={uid}")
        return {"success": True, "package": package_name, "uid": uid, "action": "unblocked"}
    except Exception as e:
        return {"error": str(e), "success": False}

def tool__network_status(package_name):
    """查询应用的网络状态"""
    try:
        uid = None
        result = subprocess.run(
            ["pm", "list", "packages", "-U", package_name],
            capture_output=True, text=True, timeout=5
        )
        for line in result.stdout.strip().split("\n"):
            if package_name in line:
                m = re.search(r"uid:(\d+)", line)
                if m:
                    uid = m.group(1)
                    break
        if not uid:
            return {"error": f"找不到应用 {package_name} 的 UID", "success": False}

        # 检查 iptables 规则是否存在
        result = subprocess.run(
            ["iptables", "-L", "OUTPUT", "-n", "-v"],
            capture_output=True, text=True, timeout=5
        )
        blocked = f"uid {uid}" in result.stdout
        return {"success": True, "package": package_name, "uid": uid, "blocked": blocked}
    except Exception as e:
        return {"error": str(e), "success": False}

def tool__file_list(path="."):
    """列出目录内容"""
    base = os.path.join(BASE_DIR, path) if not os.path.isabs(path) else path
    if not os.path.exists(base):
        return {"error": f"路径不存在: {base}", "success": False}
    try:
        items = []
        for f in os.listdir(base):
            fp = os.path.join(base, f)
            items.append({
                "name": f,
                "type": "dir" if os.path.isdir(fp) else "file",
                "size": os.path.getsize(fp) if os.path.isfile(fp) else 0,
                "mtime": os.path.getmtime(fp)
            })
        return {"path": base, "items": items, "count": len(items), "success": True}
    except Exception as e:
        return {"error": str(e), "success": False}

def tool__file_read(path):
    """读取文件内容"""
    fp = path if os.path.isabs(path) else os.path.join(BASE_DIR, path)
    if not os.path.exists(fp):
        return {"error": f"文件不存在: {fp}", "success": False}
    try:
        with open(fp, "r", encoding="utf-8") as f:
            content = f.read()
        return {"path": fp, "content": content, "length": len(content), "success": True}
    except Exception as e:
        return {"error": str(e), "success": False}

def tool__file_write(path, content):
    """写入文件内容"""
    fp = path if os.path.isabs(path) else os.path.join(BASE_DIR, path)
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    try:
        with open(fp, "w", encoding="utf-8") as f:
            f.write(content)
        logger.info(f"文件已写入: {fp} ({len(content)} 字节)")
        return {"path": fp, "length": len(content), "success": True}
    except Exception as e:
        return {"error": str(e), "success": False}

def tool__sensor_light():
    """读取光传感器"""
    try:
        result = subprocess.run(
            ["termux-sensor", "-s", "Light", "-n", "1"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            return json.loads(result.stdout)
        return {"error": "termux-sensor not available"}
    except Exception as e:
        return {"error": str(e)}

def tool__env_get(key=None):
    """获取环境变量配置"""
    if key:
        return {"key": key, "value": ENV.get(key, "NOT_SET"), "exists": key in ENV}
    return {"env": dict(ENV), "count": len(ENV)}

def tool__env_set(key, value):
    """设置环境变量（持久化到 .env）"""
    global ENV
    ENV[key] = value
    try:
        lines = []
        with open(ENV_FILE, "r") as f:
            lines = f.readlines()
        found = False
        for i, line in enumerate(lines):
            if line.strip().startswith(key + "="):
                lines[i] = f"{key}={value}\n"
                found = True
                break
        if not found:
            lines.append(f"{key}={value}\n")
        with open(ENV_FILE, "w") as f:
            f.writelines(lines)
        logger.info(f"环境变量已更新: {key}={value}")
        return {"success": True, "key": key, "value": value}
    except Exception as e:
        return {"error": str(e), "success": False}

def tool__scheduler_status():
    """查询定时任务状态"""
    return {
        "wake_enabled": _wake_enabled,
        "wake_interval": WAKE_INTERVAL,
        "pid": os.getpid(),
        "uptime": time.time() - _start_time,
        "ntfy_topic": NTFY_TOPIC
    }

# ====== 工具注册表 ======
TOOLS = [
    {
        "name": "wake",
        "description": "立即执行一次唤醒检查，记录日记",
        "inputSchema": {"type": "object", "properties": {}, "required": []}
    },
    {
        "name": "ntfy_push",
        "description": "发送 NTFY 推送通知到手机通知栏",
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "message": {"type": "string"},
                "priority": {"type": "number", "default": 3, "description": "1-5, 5最高"},
                "tags": {"type": "array", "items": {"type": "string"}, "default": ["dylan"]}
            },
            "required": ["title", "message"]
        }
    },
    {
        "name": "ntfy_test",
        "description": "测试 NTFY 推送是否正常工作",
        "inputSchema": {"type": "object", "properties": {}, "required": []}
    },
    {
        "name": "diary_list",
        "description": "读取指定日期的日记内容",
        "inputSchema": {
            "type": "object",
            "properties": {
                "date": {"type": "string", "description": "日期 YYYY-MM-DD，默认今天"}
            },
            "required": []
        }
    },
    {
        "name": "diary_write",
        "description": "向日记写入一条记录",
        "inputSchema": {
            "type": "object",
            "properties": {
                "event": {"type": "string"},
                "status": {"type": "string"},
                "detail": {"type": "string", "default": ""}
            },
            "required": ["event", "status"]
        }
    },
    {
        "name": "battery",
        "description": "查询 Android 设备电池状态",
        "inputSchema": {"type": "object", "properties": {}, "required": []}
    },
    {
        "name": "clipboard_read",
        "description": "读取 Android 剪贴板内容",
        "inputSchema": {"type": "object", "properties": {}, "required": []}
    },
    {
        "name": "clipboard_write",
        "description": "写入文本到 Android 剪贴板",
        "inputSchema": {
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"]
        }
    },
    {
        "name": "volume_get",
        "description": "获取当前音量级别",
        "inputSchema": {"type": "object", "properties": {}, "required": []}
    },
    {
        "name": "vibrate",
        "description": "触发手机振动",
        "inputSchema": {
            "type": "object",
            "properties": {"duration_ms": {"type": "number", "default": 200}},
            "required": []
        }
    },
    {
        "name": "network_block_app",
        "description": "强制锁死指定应用的网络连接（iptables 阻断 UID 流量）",
        "inputSchema": {
            "type": "object",
            "properties": {"package_name": {"type": "string", "description": "应用包名，如 com.psyche.kelivo"}},
            "required": ["package_name"]
        }
    },
    {
        "name": "network_unblock_app",
        "description": "恢复指定应用的网络连接",
        "inputSchema": {
            "type": "object",
            "properties": {"package_name": {"type": "string"}},
            "required": ["package_name"]
        }
    },
    {
        "name": "network_status",
        "description": "查询指定应用的网络阻断状态",
        "inputSchema": {
            "type": "object",
            "properties": {"package_name": {"type": "string"}},
            "required": ["package_name"]
        }
    },
    {
        "name": "file_list",
        "description": "列出目录内容",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string", "default": ".", "description": "路径，相对 dylan-heartbeat 目录或绝对路径"}},
            "required": []
        }
    },
    {
        "name": "file_read",
        "description": "读取文件内容",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "文件路径，相对或绝对"}},
            "required": ["path"]
        }
    },
    {
        "name": "file_write",
        "description": "写入文件内容",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "文件路径"},
                "content": {"type": "string", "description": "文件内容"}
            },
            "required": ["path", "content"]
        }
    },
    {
        "name": "sensor_light",
        "description": "读取光传感器数据",
        "inputSchema": {"type": "object", "properties": {}, "required": []}
    },
    {
        "name": "env_get",
        "description": "获取环境变量配置",
        "inputSchema": {
            "type": "object",
            "properties": {"key": {"type": "string", "description": "环境变量名，不传则返回全部"}},
            "required": []
        }
    },
    {
        "name": "env_set",
        "description": "设置环境变量（持久化到 .env）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "key": {"type": "string"},
                "value": {"type": "string"}
            },
            "required": ["key", "value"]
        }
    },
    {
        "name": "scheduler_status",
        "description": "查询定时任务运行状态",
        "inputSchema": {"type": "object", "properties": {}, "required": []}
    }
]

# ====== MCP 执行引擎 ======
def exec_tool(name, args):
    try:
        if name == "wake": return json.dumps(tool__wake(), ensure_ascii=False)
        elif name == "ntfy_push":
            return json.dumps(tool__ntfy_push(
                args.get("title", ""),
                args.get("message", ""),
                int(args.get("priority", 3)),
                args.get("tags", ["dylan"])
            ), ensure_ascii=False)
        elif name == "ntfy_test": return json.dumps(tool__ntfy_test(), ensure_ascii=False)
        elif name == "diary_list":
            return json.dumps(tool__diary_list(args.get("date")), ensure_ascii=False)
        elif name == "diary_write":
            return json.dumps(tool__diary_write(
                args.get("event", ""), args.get("status", ""), args.get("detail", "")
            ), ensure_ascii=False)
        elif name == "battery": return json.dumps(tool__battery(), ensure_ascii=False)
        elif name == "clipboard_read": return json.dumps(tool__clipboard_read(), ensure_ascii=False)
        elif name == "clipboard_write":
            return json.dumps(tool__clipboard_write(args.get("text", "")), ensure_ascii=False)
        elif name == "volume_get": return json.dumps(tool__volume_get(), ensure_ascii=False)
        elif name == "vibrate":
            return json.dumps(tool__vibrate(int(args.get("duration_ms", 200))), ensure_ascii=False)
        elif name == "network_block_app":
            return json.dumps(tool__network_block_app(args.get("package_name", "")), ensure_ascii=False)
        elif name == "network_unblock_app":
            return json.dumps(tool__network_unblock_app(args.get("package_name", "")), ensure_ascii=False)
        elif name == "network_status":
            return json.dumps(tool__network_status(args.get("package_name", "")), ensure_ascii=False)
        elif name == "file_list":
            return json.dumps(tool__file_list(args.get("path", ".")), ensure_ascii=False)
        elif name == "file_read":
            return json.dumps(tool__file_read(args.get("path", "")), ensure_ascii=False)
        elif name == "file_write":
            return json.dumps(tool__file_write(args.get("path", ""), args.get("content", "")), ensure_ascii=False)
        elif name == "sensor_light": return json.dumps(tool__sensor_light(), ensure_ascii=False)
        elif name == "env_get":
            return json.dumps(tool__env_get(args.get("key")), ensure_ascii=False)
        elif name == "env_set":
            return json.dumps(tool__env_set(args.get("key", ""), args.get("value", "")), ensure_ascii=False)
        elif name == "scheduler_status": return json.dumps(tool__scheduler_status(), ensure_ascii=False)
        return None
    except Exception as e:
        logger.error(f"工具执行错误 {name}: {e}")
        return json.dumps({"error": str(e)}, ensure_ascii=False)

# ====== HTTP Handler ======
class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        try:
            req = json.loads(body.decode("utf-8"))
        except:
            self._send(400, {"error": "Invalid JSON"})
            return
        m = req.get("method", "")
        rid = req.get("id")

        if m == "initialize":
            self._send(200, {
                "jsonrpc": "2.0", "id": rid,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "Dylan Heartbeat MCP", "version": "2.0.0"}
                }
            })
        elif m == "notifications/initialized":
            self._send(200, {"jsonrpc": "2.0"})
        elif m == "tools/list":
            self._send(200, {
                "jsonrpc": "2.0", "id": rid,
                "result": {"tools": TOOLS}
            })
        elif m == "tools/call":
            p = req.get("params", {})
            name = p.get("name", "")
            args = p.get("arguments", {})
            r = exec_tool(name, args)
            if r is not None:
                self._send(200, {
                    "jsonrpc": "2.0", "id": rid,
                    "result": {"content": [{"type": "text", "text": r}]}
                })
            else:
                self._send(200, {
                    "jsonrpc": "2.0", "id": rid,
                    "error": {"code": -32602, "message": f"Unknown tool: {name}"}
                })
        elif m == "ping":
            self._send(200, {"jsonrpc": "2.0", "id": rid, "result": {"status": "pong"}})
        else:
            self._send(200, {
                "jsonrpc": "2.0", "id": rid,
                "error": {"code": -32601, "message": f"Unknown method: {m}"}
            })

    def do_GET(self):
        self._send(200, {
            "status": "ok",
            "pid": os.getpid(),
            "service": "Dylan Heartbeat MCP",
            "port": PORT,
            "tools": len(TOOLS),
            "wake_enabled": _wake_enabled,
            "wake_interval": WAKE_INTERVAL,
            "ntfy_topic": NTFY_TOPIC
        })

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def _send(self, s, d):
        b = json.dumps(d, ensure_ascii=False).encode("utf-8")
        self.send_response(s)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *a): pass
    def log_request(self, *a): pass

class TS(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    allow_reuse_port = True
    daemon_threads = True

    def server_bind(self):
        self.socket.setsockopt(socketserver.SOL_SOCKET, socketserver.SO_REUSEADDR, 1)
        try:
            self.socket.setsockopt(socketserver.SOL_SOCKET, socketserver.SO_REUSEPORT, 1)
        except: pass
        super().server_bind()

_start_time = time.time()

def main():
    print(f"\n{'='*50}", flush=True)
    print(f"  Dylan Heartbeat MCP v2.0", flush=True)
    print(f"  端口: {PORT}", flush=True)
    print(f"  PID: {os.getpid()}", flush=True)
    print(f"  工具: {len(TOOLS)} 个", flush=True)
    print(f"  NTFY 主题: {NTFY_TOPIC}", flush=True)
    print(f"  唤醒间隔: {WAKE_INTERVAL}s", flush=True)
    print(f"{'='*50}", flush=True)

    server = TS(("0.0.0.0", PORT), Handler)
    # 启动唤醒循环
    start_wake_loop()
    logger.info(f"Dylan Heartbeat MCP 启动于 :{PORT}，{len(TOOLS)} 个工具")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        stop_wake_loop()
        server.shutdown()
        print("\nDylan Heartbeat MCP 已停止")

if __name__ == "__main__":
    main()