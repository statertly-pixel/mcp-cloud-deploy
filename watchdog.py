#!/usr/bin/env python3
"""
MCP Watchdog — 健康监控（云服务器版）
在云服务器上，systemd 已提供自动重启，此脚本仅用于健康报告。
"""
import os, sys, time, socket, json, urllib.request, logging
from pathlib import Path

LOG_FILE = Path("/var/log/mcp/watchdog.log")
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(str(LOG_FILE), encoding="utf-8"), logging.StreamHandler(sys.stderr)])
log = logging.getLogger("watchdog")

SERVICES = [
    {"name":"Emotion MCP","port":8934,"url":"http://127.0.0.1:8934/"},
    {"name":"Web MCP","port":8935,"url":"http://127.0.0.1:8935/"},
    {"name":"Search MCP","port":8936,"url":"http://127.0.0.1:8936/"},
    {"name":"Desire System","port":8937,"url":"http://127.0.0.1:8937/"},
    {"name":"Firecrawl MCP","port":8939,"url":"http://127.0.0.1:8939/"},
    {"name":"Unified Gateway","port":8933,"url":"http://127.0.0.1:8933/"},
    {"name":"CloudMusic MCP","port":8931,"url":"http://127.0.0.1:8931/"},
    {"name":"Skills Repository","port":8940,"url":"http://127.0.0.1:8940/health"},
    {"name":"Chrome Bridge","port":9224,"url":"http://127.0.0.1:9224/health"},
]

def check(url, timeout=5):
    try:
        r = urllib.request.Request(url, headers={"User-Agent":"watchdog/1.0"})
        urllib.request.urlopen(r, timeout=timeout)
        return True
    except: return False

def main():
    log.info("="*50)
    log.info("MCP Watchdog started — checking every 60s")
    log.info(f"Monitoring {len(SERVICES)} services")
    all_ok = True
    for svc in SERVICES:
        ok = check(svc["url"])
        status = "✓" if ok else "✗"
        log.info(f"  {status} {svc['name']} (:{svc['port']})")
        if not ok: all_ok = False
    if all_ok:
        log.info("All services OK")
    else:
        log.warning("Some services are down — systemd will auto-restart")
    while True:
        time.sleep(60)
        for svc in SERVICES:
            if not check(svc["url"]):
                log.warning(f"{svc['name']} is DOWN — systemd should auto-restart")
            else:
                log.debug(f"{svc['name']} OK")

if __name__ == "__main__":
    main()
