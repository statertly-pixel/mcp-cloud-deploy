---
name: media-recommender
description: "Cross-platform personalized recommendations for Bilibili/NetEase/Ximalaya"
version: 1.0.0
author: Reasonix Migrated
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [recommendation, media, bilibili, music, podcast]
category: media
    source: reasonix-migration
---
# Skill: media-recommender 内容推荐助手

覆盖 **B站** · **网易云音乐** · **喜马拉雅**，提供真正基于你账号的**个性化推荐**，以及无需登录的**智能搜索**。

---

## 快速开始

```
# 🆕 第一次使用：完成登录（只需一次）
/media-recommender setup 全部

# 之后直接推荐
/media-recommender 推荐 B站 今日推荐
/media-recommender 推荐 网易云 每日推荐
/media-recommender 推荐 喜马拉雅 猜你喜欢
/media-recommender 推荐 全部 今日精选

# 搜索（无需登录）
/media-recommender 搜索 B站 AI教程
/media-recommender 搜索 网易云 古风
/media-recommender 搜索 喜马拉雅 心理学
```

---

## Cookie 存储

- **路径**：`D:\reasonix\media-cookies\`
- **文件**：`bilibili.json` / `netease.json` / `ximalaya.json`
- **格式**：Playwright `context.cookies()` 原生 JSON 数组
- **生命周期**：登录后永久有效，除非手动登出或过期

---

## 第一阶段：Setup — 登录 & 捕获 Cookie

### 通用流程

对每个平台执行以下步骤：

```
1. browser_navigate → 平台首页
2. browser_snapshot → 确认页面加载，找到登录入口
3. browser_click → 点击「登录」按钮
4. 等待登录弹窗/页面出现
5. browser_snapshot → 找到「扫码登录」选项
6. browser_click → 切换到扫码登录
7. browser_take_screenshot(filename="{platform}-qrcode.png") → 截图二维码（存图片文件夹）
8. 提示用户：用手机 App 扫描二维码
9. browser_wait_for(time=60) → 等待扫码完成
10. browser_snapshot → 确认已登录（检测用户昵称/头像）
11. browser_run_code_unsafe → 提取 Cookie（保留平台相关域名）
12. write_file → 保存到 D:\reasonix\media-cookies\{platform}.json
13. 告知用户：{平台} 登录成功！
```

### 各平台登录

#### B站

- 首页：`https://www.bilibili.com/`
- 域名过滤：`bilibili.com`
- 关键 Cookie：`SESSDATA`, `bili_jct`, `DedeUserID`

```javascript
// 提取 Cookie
async (page) => {
  const cookies = await page.context().cookies();
  return JSON.stringify(cookies.filter(c => c.domain.includes('bilibili.com')), null, 2);
}
```

#### 网易云音乐

- 首页：`https://music.163.com/`
- 域名过滤：`163.com`
- 关键 Cookie：`MUSIC_U`, `MUSIC_A`, `__csrf`

```javascript
async (page) => {
  const cookies = await page.context().cookies();
  return JSON.stringify(cookies.filter(c => c.domain.includes('163.com')), null, 2);
}
```

#### 喜马拉雅

- 首页：`https://www.ximalaya.com/`
- 域名过滤：`ximalaya.com`
- 关键 Cookie：`_xmAuth`, `token`

```javascript
async (page) => {
  const cookies = await page.context().cookies();
  return JSON.stringify(cookies.filter(c => c.domain.includes('ximalaya.com')), null, 2);
}
```

---

## 第二阶段：个性化推荐（需已登录）

### 通用流程

```
1. read_file → 读取 D:\reasonix\media-cookies\{platform}.json
2. 解析 JSON，提取 name=value 拼接为 Cookie 字符串
3. 用 curl + Cookie Header 调用个性化 API
4. 解析响应，格式化输出
```

> 备选方案（当 API 不可用时）：
> 用 `browser_run_code_unsafe` 注入 Cookie 到浏览器，
> 然后 `browser_navigate` 访问推荐页面，
> 用 `browser_snapshot` 提取内容。

### B站 个性化推荐

#### 今日推荐

```bash
curl -s \
  -H "Cookie: {cookie_string}" \
  -H "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36" \
  -H "Referer: https://www.bilibili.com/" \
  "https://api.bilibili.com/x/web-interface/index/top/rcmd?fresh_type=3&ps=20"
```

解析 `data.item[]` → 标题/UP主/播放量/BV号/推荐理由

#### 关注动态

```bash
curl -s -H "Cookie: {cookie_string}" \
  "https://api.bilibili.com/x/relation/feed?ps=20"
```

### 网易云 个性化推荐

#### 每日推荐歌曲

```bash
curl -s \
  -H "Cookie: {cookie_string}" \
  -H "User-Agent: Mozilla/5.0" \
  "https://music.163.com/api/v3/discovery/recommend/songs"
```

解析 `data.dailySongs[]` → 歌名/歌手/专辑/时长

#### 每日推荐歌单

```bash
curl -s -H "Cookie: {cookie_string}" \
  "https://music.163.com/api/v1/discovery/recommend/resource"
```

解析 `data.recommend[]` → 歌单名/创建者/歌曲数/播放量/推荐语

### 喜马拉雅 个性化推荐

#### 猜你喜欢

```bash
curl -s \
  -H "Cookie: {cookie_string}" \
  -H "User-Agent: Mozilla/5.0" \
  "https://www.ximalaya.com/revision/guess/guessLike"
```

解析 `data[]` → 专辑名/主播/播放量/集数/简介

---

## 第三阶段：智能搜索（无需登录）

直接调用平台公开 API。

#### B站搜索

```
web_fetch "https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword={encodeURIComponent(关键词)}&page=1"
```

#### 网易云搜索

搜索歌曲：
```
web_fetch "https://music.163.com/api/search/get/web?csrf_token=&s={encodeURIComponent(关键词)}&type=1&offset=0&limit=20"
```

搜索歌单（推荐）：
```
web_fetch "https://music.163.com/api/search/get/web?csrf_token=&s={encodeURIComponent(关键词)}&type=1000&offset=0&limit=20"
```

#### 喜马拉雅搜索

```
web_fetch "https://www.ximalaya.com/revision/search/main?core=all&kw={encodeURIComponent(关键词)}&pageNum=1&pageSize=20"
```

---

## 第四阶段：结果格式化

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📺 B站 · 今日推荐
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. [标题]
   👤 UP主: [名称]  ▶ [播放量]  👍 [点赞]
   💡 [推荐理由]
   🔗 https://www.bilibili.com/video/[BV号]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎵 网易云 · 每日推荐
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. [歌名] — [歌手]
   💿 [专辑]  ⏱ [时长]
   🔗 https://music.163.com/#/song/[ID]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎧 喜马拉雅 · 猜你喜欢
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. [专辑名]
   👤 主播: [名称]  🎵 [集数]集  ▶ [播放量]
   🔗 https://www.ximalaya.com/[路径]
```

## 子命令参考

```
setup [平台]          — 登录并捕获 Cookie（B站/网易云/喜马拉雅/全部）
推荐 [平台] [类型]    — 个性化推荐
  B站:    今日推荐 / 关注动态
  网易云:  每日推荐 / 推荐歌单
  喜马拉雅: 猜你喜欢
搜索 [平台] [关键词]  — 智能搜索（无需登录）
全部 [模式]           — 跨平台聚合（今日精选 / 搜索）
status                — 查看登录状态
```

## Cookie 状态检查

每次推荐前：
1. 检查 `D:\reasonix\media-cookies\{platform}.json` 是否存在
2. 不存在 → 提示先 setup
3. 存在 → 轻量验证（调一次小 API）
4. 失效 → 提示重新 setup

## 注意事项

- 🛡️ Cookie 敏感，勿泄漏
- ⏰ Cookie 过期需重新 setup
- 📱 首次需手机扫码
- 🌐 网易云/喜马拉雅海外受限时自动走 web-agent
- 🖼️ 二维码截图存图片文件夹
- 🔄 API 字段可能更新，做好容错
