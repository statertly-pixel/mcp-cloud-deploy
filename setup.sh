#!/bin/bash
# ─── MCP Cloud Service — 一键部署脚本 ─────────────────────────
# Ubuntu 22.04 LTS
# 用法: sudo ./setup.sh
set -e

echo "=================================================="
echo " MCP Cloud Service — 部署脚本"
echo "=================================================="

# ── 1. 基础环境 ────────────────────────────────────────
apt update
apt install -y python3 python3-pip python3-venv python3-full curl wget git

# ── 2. Headless Chrome（用于 Chrome MCP Bridge）─────────
if ! command -v google-chrome &> /dev/null; then
    echo ">> 安装 Headless Chrome..."
    wget -q -O /tmp/chrome.deb https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
    apt install -y /tmp/chrome.deb || apt --fix-broken install -y
    rm /tmp/chrome.deb
fi

# ── 3. Python 依赖 ─────────────────────────────────────
echo ">> 安装 Python 依赖..."
# 通用依赖（纯 stdlib 服务不需要额外安装，但安装 websocket-client）
pip3 install --upgrade pip
pip3 install websocket-client

# CloudMusic MCP 需要自己的虚拟环境
echo ">> 创建 CloudMusic 虚拟环境..."
cd /opt/mcp-cloud
python3 -m venv cloud_music/.venv
source cloud_music/.venv/bin/activate
pip install --upgrade pip
pip install -r cloud_music/requirements-server.txt
deactivate

# ── 4. 创建目录 ────────────────────────────────────────
mkdir -p /opt/mcp-cloud
mkdir -p /var/log/mcp
mkdir -p /opt/mcp-cloud/chrome-profile

# ── 5. 复制服务文件 ─────────────────────────────────────
# （假设当前目录在部署包根目录下）
if [ "$(pwd)" != "/opt/mcp-cloud" ]; then
    cp -r ./* /opt/mcp-cloud/ 2>/dev/null || true
fi
cd /opt/mcp-cloud
chmod +x *.py 2>/dev/null || true

# ── 6. 配置 systemd 服务 ────────────────────────────────
echo ">> 安装 systemd 服务..."
for svc in emotion-mcp web-mcp search-mcp desire-mcp firecrawl-mcp unified-gateway cloudmusic-mcp skills-mcp; do
    cp systemd/${svc}.service /etc/systemd/system/
    systemctl daemon-reload
    systemctl enable ${svc}
    systemctl start ${svc}
    echo "  ✓ ${svc} started"
done

# Chrome Bridge 特殊处理（需要先有 Chrome 进程）
echo ">> 安装 Chrome systemd 服务..."
cp systemd/chrome-cdp.service /etc/systemd/system/
cp systemd/chrome-bridge.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable chrome-cdp chrome-bridge
systemctl start chrome-cdp
sleep 3
systemctl start chrome-bridge

echo ""
echo "=================================================="
echo " 部署完成！检查服务状态："
echo " systemctl status emotion-mcp"
echo " systemctl status web-mcp"
echo " systemctl status search-mcp"
echo " systemctl status desire-mcp"
echo " systemctl status firecrawl-mcp"
echo " systemctl status unified-gateway"
echo " systemctl status cloudmusic-mcp"
echo " systemctl status skills-mcp"
echo " systemctl status chrome-cdp"
echo " systemctl status chrome-bridge"
echo ""
echo " 日志文件：/var/log/mcp/*.log"
echo ""
echo " 全部健康检查："
echo " curl http://localhost:8934/health"
echo " curl http://localhost:8935/"
echo " curl http://localhost:8936/"
echo " curl http://localhost:8937/"
echo " curl http://localhost:8939/"
echo " curl http://localhost:8933/"
echo " curl http://localhost:8931/"
echo " curl http://localhost:8940/health"
echo " curl http://localhost:9224/health"
echo "=================================================="
