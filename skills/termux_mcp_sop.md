# Termux MCP 服务总览说明书

## 一、当前运行中的 MCP 服务

| 端口 | 服务名 | 状态 | 工具数 |
|------|--------|------|--------|
| 8935 | Web Fetch MCP | ✅ 运行中 | 6 |
| 8936 | Search MCP | ✅ 运行中 | 4 |
| 8937 | AI Fishing MCP | ✅ 运行中 | - |
| 8940 | Skills MCP | ✅ 运行中 | 5 |
| 8941 | Dylan Heartbeat MCP | 🆕 新增 | 20 |
| 8942 | ❌ 已弃用 | 旧版 Node.js 服务已停止 | - |
| 9224 | Chrome CDP MCP | 桌面端 | 2 |
| 8934 | Emotion MCP | 桌面端 | 22 |
| 8932 | Gateway MCP | 桌面端 | 43 |

## 二、地址说明

### 本机（Termux 内）访问
所有服务均监听 `0.0.0.0`，本机可用 `http://localhost:<端口>/` 访问。

### 外部设备访问
需要手机和桌面在**同一局域网**。手机 IP 为 `10.3.169.4`（当前 WiFi 下）。
桌面 IP 为 `192.168.1.88`。

如果局域网无法连接（AP 隔离/校园网），需通过 Tailscale 内网穿透。

## 三、MCP 协议规范

所有服务均使用标准 **Streamable HTTP** 协议：
- 端点：`POST http://<host>:<port>/`（部分服务也接受 `/mcp` 后缀）
- 协议版本：`2024-11-05`
- 内容类型：`application/json`
- JSON-RPC 2.0 格式

### 标准方法
```json
{"jsonrpc":"2.0","id":1,"method":"initialize"}
{"jsonrpc":"2.0","id":2,"method":"tools/list"}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"工具名","arguments":{...}}}
{"jsonrpc":"2.0","id":4,"method":"ping"}
```

## 四、各服务详细说明

### 4.1 Skills MCP (:8940)
**用途**：按需加载技能文件，让 Agent 知道怎么用各种工具。

**工具**：
- `list_skills` — 列出所有技能，可按分类筛选
- `get_skill` — 获取某个技能的完整内容
- `search_skills` — 关键字搜索技能
- `get_system_prompt` — 将选中的技能打包成系统提示
- `get_linked_file` — 获取技能附属文件

**使用规则**：
- 遇到不熟悉的 MCP 工具时，先查 skill 了解用法
- 技能文件在 `/sdcard/kelivo/skills/` 目录下

### 4.2 Dylan Heartbeat MCP (:8941)
**用途**：心跳保持、NTFY 推送通知、设备控制、网络控制

**核心工具**：
- `wake` — 唤醒检查
- `ntfy_push` — 发送通知到手机
- `ntfy_test` — 测试推送
- `network_block_app` — 封锁指定应用网络
- `network_unblock_app` — 恢复网络
- `diary_list` — 读日记
- `diary_write` — 写日记
- `battery` — 查电池
- `clipboard_read` / `clipboard_write` — 剪贴板
- `file_list` / `file_read` / `file_write` — 文件操作
- `env_get` / `env_set` — 环境变量管理

**特殊规则**：
- 唤醒间隔 300 秒，自动运行
- 封锁网络时传包名（如 `com.psyche.kelivo`）
- 所有 Termux API 工具需要 Termux:API 已安装

### 4.3 Web Fetch MCP (:8935)
**用途**：HTTP 请求、网页内容提取、抓取

**工具**：
- `fetch_url` — 获取 URL 内容
- `fetch_with_cookies` — 带 Cookie 获取（B站登录态）
- `extract_text` — 提取纯文本
- `extract_links` — 提取链接
- `batch_fetch` — 批量获取

**特殊规则**：
- B站 Cookie 已配置，可直接请求 B站 API
- 桌面端注入的 Cookie 不会传到手机端

### 4.4 Search MCP (:8936)
**用途**：搜索

**工具**：
- `arxiv_search` — 搜索 arXiv 论文
- `fetch_arxiv_paper` — 获取论文摘要
- `web_search` — 搜索互联网（可能受反爬限制）
- `search_and_fetch` — 搜索并获取第一个结果

**特殊规则**：
- arXiv 搜索最稳定，web_search 可能被限流
- 部分搜索引擎反爬会返回空结果

### 4.5 Chrome CDP MCP (:9224)
**用途**：桌面端 Chrome 浏览器控制

**工具**：
- `navigate` — 导航到 URL
- `evaluate` — 执行 JavaScript

**特殊规则**：
- 仅在桌面端可用，手机端不能直接访问
- 需要 Chrome 以 `--remote-debugging-port=9223` 启动

### 4.6 Emotion MCP (:8934)
**用途**：情绪温度感知，8 种神经递质模拟

**工具**：
- `context_analyze` — 自动分析文本上下文调整神经递质
- 其他 21 个情绪相关工具

**特殊规则**：
- 每次对话后调 `context_analyze(text)` 即可
- 初始人格基线：直接度 95%、分析深度 90%

## 五、网络控制 SOP

### 场景：Kelivo 退出后网络截断
当 Kelivo 退出后出现网络错误时：

1. 调 `network_block_app` 传 `com.psyche.kelivo`
2. 等待 3 秒
3. 调 `network_unblock_app` 传 `com.psyche.kelivo` 恢复

### 注意事项
- iptables 规则在 Termux 环境可能受限
- 如果封锁失败，检查 Termux 是否有 iptables 权限

## 六、配置文件路径

### 服务器端
- `~/dylan-heartbeat/.env` — Dylan Heartbeat 配置
- `~/dylan-heartbeat/diary/` — 日记目录
- `~/dylan-heartbeat/logs/` — 日志目录

### 技能文件
- `/sdcard/kelivo/skills/` — Kelivo 技能目录
- `~/termux-mcp-pack/services/skills-mcp/skills/` — 技能源文件

### 源代码
- `~/termux-mcp-pack/` — MCP 服务源码
- `~/dylan-heartbeat/` — Dylan Heartbeat 源码

## 七、版本历史
- 2026-07-20: 新增 Dylan Heartbeat MCP v2.0（端口 8941，20 工具）
- 2026-07-19: 部署 Emotion MCP / Web MCP / Search MCP / Skills MCP
- 2026-07-16: 初始 MCP 服务部署