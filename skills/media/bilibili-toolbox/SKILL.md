---
name: bilibili-toolbox
description: "Bilibili toolbox - trending, search, download, subtitle, play, publish"
version: 1.0.0
author: Reasonix Migrated
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [bilibili, video, media, china]
category: media
    source: reasonix-migration
---
# Skill: bilibili-toolbox — B站工具箱

B站（bilibili.com）一站式工具箱。覆盖内容消费（趋势、搜索、播放）和内容生产（下载、字幕、发布）。

> **注意：** B站为国内服务，API 直连可达，**不需要**走 web-agent 代理。

## 触发条件

- 用户以 `/bilibili <子命令>` 直接调用
- 或用户说「帮我查B站热门」「下载这个B站视频」「搜一下B站有没有XX」等

## 子命令

```
/bilibili hot [n]               热门排行（默认10）
/bilibili info <bv|av>          视频详情
/bilibili download <url|bv>     下载视频（yt-dlp → curl 降级）
/bilibili play <url|bv>         浏览器打开播放
/bilibili subtitle <bv>         下载字幕/CC → 转 SRT
/bilibili search <关键词>       搜索视频
/bilibili trending <分区ID>     分区排行榜
/bilibili publish <文件路径>    发布视频（Playwright 上传）
```

## API 参考

B站主要 API 端点（无需 Cookie 即可访问的公开 API）：

| 功能 | 端点 | 方法 |
|------|------|------|
| 热门 | `api.bilibili.com/x/web-interface/popular?pn=1&ps=<n>` | GET |
| 视频信息 | `api.bilibili.com/x/web-interface/view?bvid=<BV>` | GET |
| 播放器数据 | `api.bilibili.com/x/player/v2?bvid=<BV>` | GET |
| 分P列表 | `api.bilibili.com/x/player/pagelist?bvid=<BV>` | GET |
| 搜索 | `api.bilibili.com/x/web-interface/search/type?search_type=video&keyword=<kw>` | GET |
| 分区排行 | `api.bilibili.com/x/web-interface/ranking/v2?rid=<rid>` | GET |

### 常用分区 ID

| ID | 分区 | ID | 分区 |
|----|------|----|------|
| 1 | 动画 | 3 | 音乐 |
| 4 | 游戏 | 5 | 知识 |
| 11 | 科技 | 20 | 生活 |
| 23 | 电影 | 28 | 纪录片 |
| 160 | 直播 | 36 | 时尚 |

## 行为步骤

### 1. 热门趋势（hot）

解析 `/bilibili hot [n]`，默认 n=10，范围 1-50。

```
GET https://api.bilibili.com/x/web-interface/popular?pn=1&ps={n}
```

用 `web_fetch` 抓取 JSON → 解析 `data.list[]` → 格式化输出：

```
🔥 B站热门 Top{n}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. [视频标题]
   👤 UP主 | ▶ 播放量 | 💬 弹幕数
   BV号: BVxxxx
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

### 2. 视频信息（info）

解析 `/bilibili info <bv号|av号|完整URL>`，从 URL 中提取 BV/AV 号。

```
GET https://api.bilibili.com/x/web-interface/view?bvid={bvid}
```

用 `web_fetch` → 解析 `data` → 格式化输出：

```
📺 {标题}
━━━━━━━━━━━━━━━━━━━━━━━
UP主: {name}
时长: {duration}  分区: {tname}
播放: {view}  弹幕: {danmaku}
点赞: {like}  投币: {coin}  收藏: {favorite}
简介: {desc}
标签: {tags}
BV号: {bvid}
━━━━━━━━━━━━━━━━━━━━━━━
```

### 3. 视频下载（download）

**策略：yt-dlp 优先，curl 降级。**

```
/bilibili download https://www.bilibili.com/video/BVxxxx
/bilibili download BVxxxx
```

#### 3a. yt-dlp 方式（首选）

先检查 yt-dlp 是否可用：

```bash
yt-dlp --version
```

若未安装，用 winget 安装：
```bash
winget install yt-dlp
```

下载命令：
```bash
yt-dlp -f "bestvideo+bestaudio/best" --merge-output-format mp4 -o "~/Downloads/bilibili/%(title)s.%(ext)s" "https://www.bilibili.com/video/{bvid}"
```

#### 3b. curl 降级方式（yt-dlp 不可用时）

1. 获取视频流信息：
   ```
   GET https://api.bilibili.com/x/player/v2?bvid={bvid}&cid={cid}
   ```
   cid 从 `/x/player/pagelist` 获取。

2. 从响应 `data.dash`（或 `data.durl`）提取视频/音频流 URL。

3. 用 curl 下载并合并：
   ```bash
   curl -L -o "video.m4s" "{video_url}" -H "Referer: https://www.bilibili.com"
   curl -L -o "audio.m4s" "{audio_url}" -H "Referer: https://www.bilibili.com"
   ffmpeg -i video.m4s -i audio.m4s -c copy "output.mp4"
   ```

**输出目录：** `~/Downloads/bilibili/`

### 4. 播放（play）

```
/bilibili play BVxxxx
/bilibili play https://www.bilibili.com/video/BVxxxx
```

使用 Playwright MCP：
1. `browser_navigate` → `https://www.bilibili.com/video/{bvid}`
2. 等待页面加载（3-5s）
3. 如需自动播放，`browser_snapshot` 查看播放按钮状态
4. 可选：`browser_click` 点击播放按钮、切换清晰度
5. 保持页面打开供用户观看

### 5. 字幕下载（subtitle）

```
/bilibili subtitle BVxxxx
```

1. 获取播放器数据：
   ```
   GET https://api.bilibili.com/x/player/v2?bvid={bvid}
   ```

2. 解析 `data.subtitle.subtitles[]`：
   - `lan` — 语言代码
   - `subtitle_url` — 字幕 JSON URL
   - `lan_doc` — 语言显示名

3. 下载字幕 JSON → 转换为 SRT：

   JSON 格式：
   ```json
   {"body":[{"from":0.0,"to":5.0,"content":"字幕内容"},...]}
   ```

   SRT 转换逻辑：
   ```
   1. 遍历 body[]，索引 i 从 1 开始
   2. from/to 转为 HH:MM:SS,ms → HH:MM:SS,ms
   3. 输出：
      {i}
      {start} --> {end}
      {content}
      <空行>
   ```

4. 保存到 `~/Downloads/bilibili/subtitles/{bvid}_{lan}.srt`
5. 如有多语言字幕，列出语言选项让用户选择

### 6. 搜索（search）

```
/bilibili search <关键词>
```

```
GET https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword={encoded}&page=1
```

用 `web_fetch` → 解析 `data.result[]` → 格式化输出前 10 条：

```
🔍 搜索结果：「{关键词}」
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. [标题]
   BV: BVxxxx | ▶ {播放量} | ⏱ {时长}
   👤 {UP主}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

### 7. 分区趋势（trending）

```
/bilibili trending <分区ID>
/bilibili trending 4          # 游戏区排行
/bilibili trending             # 列出可选分区
```

```
GET https://api.bilibili.com/x/web-interface/ranking/v2?rid={rid}
```

用 `web_fetch` → 解析 `data.list[]` → 格式化输出，与 hot 格式一致。

不带参数时，列出常用分区表供用户选择。

### 8. 视频发布（publish）

```
/bilibili publish "C:\videos\my-video.mp4"
```

**前置条件：** 需要用户首次登录（Playwright 会保留 Cookie）。

使用 Playwright MCP：
1. `browser_navigate` → `https://member.bilibili.com/platform/upload/video`
2. 检查登录状态（browser_snapshot）
   - 未登录 → 提示用户扫码登录，等待 60s
3. 填写标题 → `browser_type` 或 `browser_fill_form`
4. 填写简介/标签
5. 上传视频文件 → `browser_file_upload` 选择文件
6. 等待上传完成 + 转码
7. 点击发布按钮
8. 返回视频链接

**注意：**
- 首次使用需扫码登录，之后 Playwright userDataDir 保留 Cookie
- 上传大文件等待时间较长（依赖网络带宽）
- 发布前确认用户已填写标题和分区

## 容错处理

| 问题 | 处理 |
|------|------|
| API 限流（412） | 等待 3s 重试，最多 2 次 |
| BV 号格式错误 | 提示正确格式（以 BV1 开头，10 位） |
| yt-dlp 未安装 | 提示安装，同时降级到 curl 方案 |
| ffmpeg 未安装 | 仅下载不合并，保留 m4s 分片 |
| 字幕不存在 | 告知用户该视频无字幕 |
| 播放页面加载超时 | 等待延长至 10s，或降级到 info 模式 |
| 上传需登录 | 引导用户扫码，等待完成 |

## 依赖项

| 工具 | 用途 | 安装方式 |
|------|------|----------|
| `web_fetch` | 所有 API 查询 | Reasonix 内置 |
| Playwright MCP | play / publish | 已安装 |
| `yt-dlp` | 视频下载 | `winget install yt-dlp` |
| `ffmpeg` | 音视频合并 | `winget install ffmpeg` |
| `curl` | 降级下载 | Windows 内置 |

## 注意事项

- 下载的视频仅用于个人学习研究，请尊重版权
- API 查询无需登录，下载 1080P+ 可能需要 Cookie
- 发布功能首次需要用户扫码登录，后续 Cookie 自动保留
- 所有 B 站 API 直连可访问，**不要**使用 web-agent 代理
- 字幕下载优先 AI 生成字幕（`lan` 含 `ai`），其次人工字幕
