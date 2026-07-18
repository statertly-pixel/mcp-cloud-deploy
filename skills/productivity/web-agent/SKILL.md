---
name: web-agent
description: "FlClash proxy manager - auto-start, node health check, URL fetch"
version: 2.0.0
author: Statertly + Hermes
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [proxy, network, web, flclash, tools]
category: productivity
    source: optimized
---
# Skill: 外网访问代理 (web-agent)

当用户需要**访问外网**或**检测代理状态**时调用此 SKILL。
集成 FlClash 管理 + 节点健康检测 + 智能网络请求。

## 触发条件

- 用户说需要代理 / 访问外网 / 翻墙
- 用户说「查一下代理状态」「检测节点」「测速」
- 用户提供 URL 列表需要抓取
- 用户说「启动 FlClash」「关掉代理」

## 快速命令

| 你说 | 效果 |
|------|------|
| `查代理状态` | 检测 FlClash 是否运行 + 当前节点延迟 |
| `测速` | 对当前节点做延迟测试 |
| `启动代理` | 启动 FlClash（如未运行） |
| `关掉代理` | 关闭 FlClash |
| `代理抓取 <URL>` | 通过代理访问指定链接 |
| `直连抓取 <URL>` | 不通过代理直接访问 |

## 核心操作

### 1. 检测 FlClash 状态 (`status`)

```bash
# 1. 检查进程是否运行
tasklist /FI "IMAGENAME eq FlClashCore.exe" 2>NUL | find /I "FlClashCore"
# 或检查 7890 端口
curl -x http://127.0.0.1:7890 -s -o /dev/null -w "%{http_code}" \
  --connect-timeout 5 https://www.gstatic.com/generate_204
```

**输出**: `running` (返回204) / `down` (失败)

### 2. 节点健康检测 (`test`)

通过代理访问 Google 的连通性检测端点，测量延迟：

```bash
# 测量延迟
curl -x http://127.0.0.1:7890 -s -o /dev/null -w "%{time_total}" \
  --connect-timeout 10 https://www.gstatic.com/generate_204

# 综合检测
curl -x http://127.0.0.1:7890 -s -o /dev/null -w "HTTP:%{http_code} | TTFB:%{time_starttransfer}s | Total:%{time_total}s" \
  --connect-timeout 10 https://www.google.com
```

**输出示例**:
```
🟢 代理正常 | 延迟: 0.85s | HTTP: 204
🔴 代理不可用 | 无响应
🟡 代理运行中但连接超时
```

### 3. 启动 FlClash (`start`)

仅在检测到 FlClash 未运行时才启动：

```powershell
# 检查是否已在运行
$running = Get-Process FlClashCore -ErrorAction SilentlyContinue
if (-not $running) {
  # 启动（静默，最小化到托盘）
  Start-Process -FilePath "C:\Program Files\FlClash\FlClash.exe" -WindowStyle Hidden
  # 等待代理端口就绪（最多 30 秒）
  $timeout = 30
  while ($timeout -gt 0) {
    try {
      $r = Invoke-WebRequest -Uri "http://127.0.0.1:7890" -Method GET -TimeoutSec 2
      if ($r.StatusCode -eq 204) { break }
    } catch {}
    Start-Sleep -Seconds 1
    $timeout--
  }
}
```

> 注意：FlClash.exe 本身启动 FlClashCore.exe（内核），核心进程管理代理流量。
> 如果 FlClashCore.exe 已在运行，说明代理已经就绪，无需再次启动。

### 4. 关闭 FlClash (`stop`)

```bash
taskkill /IM FlClashCore.exe /F 2>NUL
taskkill /IM FlClash.exe /F 2>NUL
```

### 5. 抓取 URL

#### 通过代理抓取
```bash
curl -x http://127.0.0.1:7890 --connect-timeout 15 -sL \
  -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36" \
  "<URL>"
```

#### 直连抓取（无代理）
```bash
curl --connect-timeout 10 -sL \
  -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36" \
  "<URL>"
```

## 智能抓取流程（URL 列表）

1. 读取 URL 列表
2. **先直连**每个 URL
3. 直连失败的标记为"需代理"
4. **仅当有需代理的 URL 时**才检查/启动 FlClash
5. 通过代理抓取失败项
6. 输出结构化报告

## FlClash 信息

| 项目 | 值 |
|------|-----|
| **安装路径** | `C:\Program Files\FlClash\FlClash.exe` |
| **内核进程** | `FlClashCore.exe`（实际管理代理） |
| **配置路径** | `%AppData%\com.follow\clash\config.yaml` |
| **代理地址** | `http://127.0.0.1:7890` (mixed-port) |
| **混合端口** | 7890 (HTTP/SOCKS5) |
| **GUI 端口** | 桌面版自带界面 |
| **系统托盘** | 默认最小化到托盘 |
| **服务进程** | `FlClashHelperService.exe`（辅助服务） |

## 节点延迟测试

| 测试目标 | 命令 | 说明 |
|----------|------|------|
| 基础连通 | `https://www.gstatic.com/generate_204` | 返回204=正常 |
| Google 延迟 | `https://www.google.com` | 完整延迟测量 |
| Cloudflare | `https://www.cloudflare.com/cdn-cgi/trace` | 返回访问者信息 |

## 智能策略（避免误杀）

- **不随意关闭 FlClash** — FlClash 通常是常驻的，不需要每次抓取完就关掉
- **只关你明确要求关的** — 你说"关掉代理"时才关
- **启动前先检测** — 已在运行就不重复启动
- **分进程管理** — 核心进程是 FlClashCore.exe，GUI 进程是 FlClash.exe

## 协作 SKILL

| SKILL | 关系 |
|-------|------|
| `auto-proxy` | **上层封装** — 优先使用 auto-proxy 处理代理需求，web-agent 是底层实现 |
| `knowledge-crawler` | 知识采集时通过本 SKILL 走代理 |

## 注意事项

- FlClash 启动后自动创建系统托盘图标，不需要每次手动操作
- 如果你一直开着代理，大部分时间不需要调用 `start` / `stop`
- 只需要 `status` / `test` 来确认当前节点是否可用
- 节点由 FlClash GUI 管理，我不会直接修改 config.yaml（避免搞乱规则）


