# Dylan Heartbeat MCP — Termux 手机端网关服务

**端口**: 8941 | **工具数**: 20 | **依赖**: 零（纯 Python stdlib）

Termux 内运行的 MCP 标准协议服务，提供心跳保持、NTFY 推送、设备控制、网络控制等功能。

## 快速部署

### 1. 推送代码到手机

```bash
# 从电脑推送
adb push dylan_heartbeat_mcp.py /sdcard/Download/

# 在 Termux 内复制
cp /sdcard/Download/dylan_heartbeat_mcp.py ~/dylan-heartbeat/
```

### 2. 配置 .env

```bash
cd ~/dylan-heartbeat
cat > .env << 'EOF'
NTFY_TOPIC=dylan_hb_$(whoami)_$(date +%Y%m%d)
NTFY_SERVER=https://ntfy.sh
WAKE_INTERVAL=300
SIMULATION_MODE=false
PORT=8941
HOST=0.0.0.0
EOF
```

### 3. 启动

```bash
cd ~/dylan-heartbeat
nohup python3 dylan_heartbeat_mcp.py > logs/server.log 2>&1 &
```

### 4. 验证

```bash
curl http://localhost:8941/
# 应返回: {"status":"ok","tools":20,...}
```

## 工具列表

| 类别 | 工具 |
|------|------|
| 心跳唤醒 | `wake`, `scheduler_status` |
| NTFY 推送 | `ntfy_push`, `ntfy_test` |
| 日记管理 | `diary_list`, `diary_write` |
| 设备传感器 | `battery`, `volume_get`, `sensor_light`, `vibrate` |
| 剪贴板 | `clipboard_read`, `clipboard_write` |
| 文件管理 | `file_list`, `file_read`, `file_write` |
| 网络控制 | `network_block_app`, `network_unblock_app`, `network_status` |
| 环境变量 | `env_get`, `env_set` |

## 架构说明

```
┌─────────────────────┐     ┌──────────────────┐
│   Kelivo (手机端)    │────▶│  Termux MCP 服务  │
│   MCP 客户端         │◀────│  :8941           │
└─────────────────────┘     └───────┬──────────┘
                                    │
                          ┌─────────▼──────────┐
                          │  Termux:API 工具    │
                          │  (battery/clip/vol) │
                          │  iptables 网络控制  │
                          │  NTFY 推送通知      │
                          └────────────────────┘
```

## 端口规划

- 8935 — Web Fetch MCP
- 8936 — Search MCP
- 8937 — AI Fishing MCP
- 8940 — Skills MCP
- 8941 — **Dylan Heartbeat MCP** 🆕
- 8942 — ❌ 已弃用（旧版 Node.js 服务）

## 协议

标准 Streamable HTTP MCP 协议：
- 端点: `POST http://<host>:8941/`
- 协议版本: `2024-11-05`
- 内容类型: `application/json`