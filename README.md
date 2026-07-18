# MCP Cloud Migration — 腾讯云部署包

将桌面端 MCP 服务迁移至腾讯云服务器。

## 架构

```
云服务器 (Ubuntu 22.04, 公网 IP)
├── :8931  CloudMusic MCP
├── :8933  Unified Gateway (聚合入口)
├── :8934  Emotion MCP v3
├── :8935  Web Fetch/Scrape MCP
├── :8936  Search & Knowledge MCP
├── :8937  Desire System
├── :8939  Firecrawl Local MCP
├── :8940  Skills Repository MCP 🌟 手机 Agent 专用
├── :9224  Chrome MCP Bridge (+ :9223 Chrome CDP)

本地 Windows (保留)
└── :8932  Computer Control (Windows-only, pyautogui/mss)

手机 Termux (保留)
├── :8383  GPS MCP
└── :8585  FlClash MCP
```

## 快速部署

```bash
# 1. SSH 到服务器
ssh ubuntu@<你的服务器IP>

# 2. 上传部署包（在本地执行）
cd C:\Users\state\deploy-mcp-to-cloud
scp -r ./* ubuntu@<IP>:~/mcp-cloud/

# 3. 在服务器上执行
ssh ubuntu@<IP>
cd ~/mcp-cloud
chmod +x setup.sh
sudo ./setup.sh
```

## 安全组（防火墙）开放端口

腾讯云控制台 → 安全组 → 入站规则：
- TCP 8931-8940
- TCP 9223-9224
