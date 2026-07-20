# MCP Cloud Migration — MCP 服务部署包

多平台 MCP 服务部署，覆盖桌面端 Linux/Windows 和手机端 Termux。

## 架构

```
┌─────────────────────────────────────────────────┐
│                   桌面端 (Linux)                  │
│  :8931 CloudMusic  :8933  Gateway               │
│  :8934 Emotion     :8935  Web Fetch             │
│  :8936 Search      :8937  Desire                │
│  :8939 Firecrawl   :8940  Skills                │
│  :9224 Chrome CDP                               │
└─────────────────────────────────────────────────┘
                          │
┌─────────────────────────────────────────────────┐
│                   手机端 (Termux)                 │
│  :8383  GPS MCP    :8585  FlClash MCP           │
│  :8941  Dylan Heartbeat MCP 🆕                  │
└─────────────────────────────────────────────────┘
```

## 服务列表

### 桌面端 (Linux/Windows)

| 端口 | 服务 | 说明 |
|------|------|------|
| 8931 | CloudMusic MCP | 网易云音乐 API |
| 8933 | Unified Gateway | 聚合入口 |
| 8934 | Emotion MCP v3 | 情绪温度感知 |
| 8935 | Web Fetch MCP | 网页抓取 |
| 8936 | Search MCP | 搜索 |
| 8937 | Desire System | 欲望系统 |
| 8939 | Firecrawl MCP | 爬虫 |
| 8940 | Skills MCP | 技能仓库 🆕 |
| 9224 | Chrome MCP | 浏览器控制 |
| 8932 | Computer Control | Windows-only (pyautogui/mss) |

### 手机端 (Termux, Android)

| 端口 | 服务 | 说明 |
|------|------|------|
| 8383 | GPS MCP | 定位 |
| 8585 | FlClash MCP | 代理控制 |
| 8941 | Dylan Heartbeat MCP | 心跳/通知/设备控制/网络控制 🆕 |

## 快速部署

### 桌面端
```bash
# SSH 到服务器
ssh ubuntu@<你的服务器IP>

# 上传
cd <本地路径>
scp -r ./* ubuntu@<IP>:~/mcp-cloud/

# 执行
chmod +x setup.sh
sudo ./setup.sh
```

### 手机端 (Termux)

```bash
# 安装依赖
pkg install python termux-api

# 启动 Dylan Heartbeat
cd ~/dylan-heartbeat/
nohup python3 dylan_heartbeat_mcp.py > logs/server.log 2>&1 &
```

## 端口规划

- 8931-8940 — 桌面端 MCP 服务
- 9223-9224 — Chrome 调试
- 8383, 8585 — 手机端旧服务
- 8941 — 手机端新服务 (Dylan Heartbeat)
- 8942 — 已弃用