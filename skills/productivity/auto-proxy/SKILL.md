---
name: auto-proxy
description: "Intelligent proxy coordinator - auto-detect blocked sites, manage FlClash, node health monitoring, subscription refresh"
version: 1.1.0
author: Statertly + Hermes
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [proxy, network, flclash, automation, web]
category: productivity
    source: custom
    auto-load: true
---
# Skill: auto-proxy — 智能代理协调器

自动管理 FlClash 代理，使 Hermes 在访问外网时无感使用代理。

## 核心逻辑

```
用户请求访问外网
    │
    ├─ 国内可达 (B站/百度/京东等) → 直连，不碰代理
    │
    └─ 需要代理 (Google/Wiki/GitHub等)
            │
            ├─ FlClash 已在运行 → 直接通过代理访问
            │
            └─ FlClash 未运行
                    ├─ 启动 FlClash（静默后台）
                    ├─ 等待就绪（最多 30s）
                    └─ 通过代理访问
```

## 需要代理的域名列表

| 类别 | 域名 | 说明 |
|------|------|------|
| 🔍 搜索 | `google.com` | 搜索引擎、学术搜索 |
| 📖 百科 | `wikipedia.org`, `wikimedia.org` | 维基百科 |
| 💻 代码 | `github.com`, `githubusercontent.com`, `git.io` | GitHub 偶尔需要 |
| 🤖 AI | `openai.com`, `anthropic.com` | API 文档/模型 |
| 🎥 视频 | `youtube.com`, `ytimg.com` | 有时需要查资料 |
| 📦 包管理 | `pypi.org`, `npmjs.org`, `rubygems.org` | 偶尔被墙 |
| 🌐 社交 | `twitter.com`, `x.com`, `reddit.com`, `discord.com` | 内容获取 |
| 📰 新闻 | `reuters.com`, `bbc.com`, `nytimes.com` | 查新闻 |
| 📚 学术 | `arxiv.org`, `scholar.google.com`, `semanticscholar.org` | 论文 |
| 🛡️ Cloudflare | 被 Cloudflare 挡的源站 | 自动降级到浏览器访问 |

## 触发条件

**自动触发（model-invoked，建议默认加载）:**

- Hermes 需要访问任何外网 URL 时，在发起请求前自动调用此 SKILL 判断是否需要代理
- 具体流程：`web_fetch` 或 `curl` 直连失败 → 自动调用本 SKILL → 检查/启动 FlClash → 通过代理重试

**用户主动调用：**

| 你说 | 我做 |
|------|------|
| `代理状态` | 检查 FlClash 是否运行 + 当前节点延迟 |
| `测速` | 测当前节点的连通性 + 延迟 |
| `刷新订阅` | 从订阅链接拉取最新配置 |
| `启动代理` / `开代理` | 启动 FlClash（如未运行） |
| `关掉代理` | 关闭 FlClash |
| `换节点` | 列出可用节点让你选 |
| `哪个节点最快` | 测所有节点的延迟，推荐最快的 |

## 操作步骤

### 1. 检查代理可用性 (`proxy_check`)

```bash
# 检查 FlClashCore 进程
powershell.exe -Command "Get-Process FlClashCore -ErrorAction SilentlyContinue | Select-Object Id"

# 检查 7890 端口是否响应
curl -x http://127.0.0.1:7890 -s -o /dev/null -w "%{http_code}:%{time_total}s" \
  --connect-timeout 5 https://www.gstatic.com/generate_204
```

**返回值：**
- `204:0.3s` → ✅ 代理正常，延迟 0.3s
- `000:0.0s` → ❌ 代理不可用（无进程或端口不通）

### 2. 启动 FlClash (`proxy_start`)

仅在 FlClash 未运行时才启动：

```powershell
# 启动 FlClash，最小化到托盘
Start-Process -FilePath "C:\Program Files\FlClash\FlClash.exe" -WindowStyle Hidden

# 等待就绪（最多 30 秒）
$timeout = 30
while ($timeout -gt 0) {
  try {
    $r = Invoke-WebRequest -Uri "http://127.0.0.1:7890" -Method GET -TimeoutSec 2
    if ($r) { break }
  } catch {}
  Start-Sleep -Seconds 1
  $timeout--
}
```

### 3. 关闭 FlClash (`proxy_stop`)

```powershell
Stop-Process -Name "FlClashCore" -Force -ErrorAction SilentlyContinue
Stop-Process -Name "FlClash" -Force -ErrorAction SilentlyContinue
```

### 4. 节点延迟测试 (`proxy_test`)

```bash
# 基础连通性测试（返回 204 即正常）
curl -x http://127.0.0.1:7890 -s -o /dev/null -w "Time: %{time_total}s | HTTP: %{http_code}" \
  --connect-timeout 10 https://www.gstatic.com/generate_204

# 完整访问测试
curl -x http://127.0.0.1:7890 -sL -o /dev/null -w "Time: %{time_total}s | HTTP: %{http_code} | Size: %{size_download}" \
  --connect-timeout 10 https://www.google.com
```

### 5. 智能 URL 抓取 (`proxy_fetch <URL>`)

这是核心功能——自动判断是否需要代理：

```
1. 解析 URL，检查域名是否在「需要代理」列表中
2. 如果明显是国内站点 → 直连
3. 如果可能是外网站点：
   a. 先直连 (curl --connect-timeout 8)
   b. 直连失败 → 检查 FlClash → 启动（如需）→ 代理抓取
4. 返回结果
```

#### 直连抓取
```bash
curl -sL --connect-timeout 8 -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36" \
  "<URL>" -o /tmp/result.html -w "HTTP:%{http_code}"
```

#### 代理抓取
```bash
curl -x http://127.0.0.1:7890 -sL --connect-timeout 15 \
  -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36" \
  "<URL>" -o /tmp/result.html -w "HTTP:%{http_code}"
```

#### 订阅类 URL 特殊处理
```bash
# 订阅链接通常需要 ClashMeta UA
curl -x http://127.0.0.1:7890 -sL --connect-timeout 15 \
  -A "ClashMeta/1.18" \
  "<订阅URL>"
```

### 6. 刷新订阅 (`proxy_refresh`)

从订阅链接拉取最新配置。**订阅源防盗链策略：** 很多订阅服务器（如野鲨云）会检查 User-Agent，必须使用 `ClashMeta/1.18` 才能访问，普通浏览器 UA 会返回 403 Cloudflare。

```bash
curl -x http://127.0.0.1:7890 -sL --connect-timeout 15 \
  -A "ClashMeta/1.18" \
  "<订阅URL>"
```

> ⚠️ **重要：订阅刷新会覆盖 config.yaml！** FlClash 的配置是「基础配置（~100 行）+ 订阅内容（~11000 行）」混合结构。订阅刷新用`downloadConfig.js`拉取完整替换，之前手动加的直连排除规则（Ubisoft/Baidu/Quark 等）可能会被清掉。
>
> **每次订阅刷新后，如果手动添加的排除规则丢了，告诉我一声「加回排除规则」，我会重新注入。**
>
> 推荐做法：在 FlClash GUI 的「设置」里添加自定义规则，这样 GUI 自己管理不被覆盖。如果 GUI 不支持，那就手动加在 config.yaml `rules:` 列表最前面（Clash 规则 top-down 匹配，排前面的优先）。

### 7. 自动恢复 (`proxy_watchdog`)

当检测到代理突然不可用时：

```
1. 重试 3 次，每次间隔 3 秒
2. 仍不可用 → 关闭所有 FlClash 进程
3. 重新启动 FlClash
4. 等待就绪
5. 再测一次
6. 仍然失败 → 报告「代理异常，建议检查网络/订阅是否过期」
```

## 性能优化建议

### 当前可做的优化
| 优化项 | 做法 |
|--------|------|
| 减少启动次数 | FlClash 常驻运行，不需要每次用完就关 |
| 智能重试 | 网络波动时自动重试，不直接报错 |
| 缓存订阅 | 抓到的订阅保存到临时文件，下次优先用缓存 |
| 并行测速 | 同时测多个站点的延迟 |

### 关于替代 FlClash
**Hermes 不能完全替代 FlClash**，原因：
- FlClash = Clash Meta 内核 + GUI
- Clash Meta 是一个 **网络层代理**，处理 TUN/Virtual NIC、加密协议（VLESS/Trojan/AnyTLS）、系统级流量路由
- Hermes 通过 `curl -x` 只能代理应用层的 HTTP/HTTPS 请求
- 无法代理：系统其他进程的流量、UDP/TCP 直连、游戏（如 War Thunder/R6）、Steam 下载

**Hermes 能做的优化：**
- 智能判断哪些流量走代理（避免不必要的代理调用）
- 检测节点健康，在节点不可用时自动重试
- 统一管理订阅刷新
- 提供 CLI 便捷命令（测速、切节点、看状态）

## 输出格式

### 状态报告
```
🟢 FlClash 运行中 | 延迟: 0.28s | HTTP 204
节点: 🚀 节点选择 (当前: 自动选择)
进程: FlClashCore PID 11960 / FlClash PID 2796
```

```
🔴 FlClash 未运行
```

### 抓取报告
```
📡 智能抓取: https://www.google.com
  ├─ 直连: ❌ (超时)
  ├─ 代理: ✅ HTTP 200 | 1.2s | 14KB
  └─ 结果: 成功
```

### 测速报告
```
⚡ 代理延迟测试
━━━━━━━━━━━━━━━━━━━━
  Google 204:  ▰▰▰▰▰▰▰▰▰░ 285ms
  Google首页:  ▰▰▰▰▰▰▰▰░░ 1.2s
  Cloudflare:  ▰▰▰▰▰▰▰▰▰▰ 112ms
━━━━━━━━━━━━━━━━━━━━
  综合评分: 🟢 良好
```

## 支持文件

| 文件 | 用途 |
|------|------|
| `scripts/flclash-safe-start.vbs` | FlClash 安全启动脚本（先重置代理再启动，防重启断网） |
| `templates/windows-startup-vbs-template.vbs` | Windows 开机自启 VBS 脚本通用模板 |
| `references/proxy-exclusion-rules.md` | 育碧/百度网盘/夸克网盘直连排除规则完整清单 |

### 开机自启文件（实际部署在 Startup 文件夹）
```
C:\Users\state\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup\
├── FlClash-SafeStart.vbs    # 重置代理 → 启动 FlClash
├── Hermes-Gateway.vbs       # 启动 Telegram Bot 网关
└── Hermes Desktop.lnk       # Hermes 桌面客户端
```

## 注意事项

- FlClash 推荐常驻运行（已设置开机自启最小化），减少启动等待
- 需要访问外网时先直连再代理——国内站不会被代理拖慢
- 不要在代理状态下访问国内的敏感服务（如银行）
- 订阅链接涉及个人密钥，不要外传
- 如果节点持续不可用，可能是订阅过期——需要去野鲨云官网续费
- 如需手动更新 config.yaml，告诉我在 FlClash GUI 里点「刷新」按钮

## 协作 SKILL

| SKILL | 关系 |
|-------|------|
| `web-agent` | 底层 FlClash 管理（本 SKILL 是其上层封装） |
| `knowledge-crawler` | 知识采集时通过本 SKILL 走代理 |
| `media-recommender` | 网易云/喜马拉雅国内直连，B站直连 |
