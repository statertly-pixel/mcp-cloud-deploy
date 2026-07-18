---
name: knowledge-crawler
description: "Knowledge base collector - Wikipedia/Baidu Baike/National Museum"
version: 1.0.0
author: Reasonix Migrated
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [knowledge, wiki, research, china]
category: research
    source: reasonix-migration
---
# Skill: knowledge-crawler — 知识库采集器

从 Wikipedia、百度百科、中国国家博物馆三个来源采集知识数据，存入本地知识库。

## 触发条件

- 用户要求「采集」「爬取」「收集」某个主题的知识
- 用户说「帮我查一下XXX的历史/定义/背景」

## 用法

```
/knowledge-crawler <主题词> [--source wiki|baike|museum|all]
```

默认 `--source all`。

## 知识库路径

知识文件存储在 workspace 的 `knowledge/` 目录下。运行时用 `write_file` 写入 `./knowledge/<source>/<主题>.md`。

```
knowledge/
  ├── wiki/             Wikipedia 采集
  ├── baike/            百度百科采集
  ├── national-museum/  国博采集
  └── evolved/          进化知识
```

## 行为步骤

### 1. 解析采集任务
- 提取主题词
- 确定数据源范围（默认 all）
- 确保 knowledge 子目录存在

### 2. Wikipedia 采集（源：wiki）
Wikipedia 国内被墙，需代理。
1. 调用 Wikipedia API：`https://zh.wikipedia.org/w/api.php?action=query&list=search&srsearch=<关键词>&format=json&srlimit=5`
2. 直连失败则调用 `/web-agent` 代理
3. 提取 pageid → 获取摘要 → 保存为 `./knowledge/wiki/<主题>.md`

### 3. 百度百科采集（源：baike）
百度百科反爬严格，`web_fetch` 直连 `/item/` 通常返回 403。
- **首选**：Playwright 浏览器访问 `https://baike.baidu.com/item/<词条>`
- **降级**：访问搜索页 `https://baike.baidu.com/search?word=<词条>`
- 提取摘要 → 保存为 `./knowledge/baike/<主题>.md`

### 4. 中国国家博物馆采集（源：museum）
国博依赖 JS 渲染，必须用 Playwright。
- 访问 `https://www.chnmuseum.cn/zp/zpml/`
- 提取藏品信息 → 保存为 `./knowledge/national-museum/<主题>.md`
- 备选：通过百度百科间接获取

### 5. 导入 memorix
```bash
memorix memory store --text "knowledge:<主题> [source:<源>] <摘要前200字>" --title "<主题>"
```
> BM25 中文分词有限，文件系统 grep 是主要检索手段。

### 6. 返回采集报告
```
📚 知识采集完成：<主题词>
✅ Wikipedia   : knowledge/wiki/<主题>.md
✅ 百度百科    : knowledge/baike/<主题>.md
✅ 国家博物馆  : knowledge/national-museum/<主题>.md
```

## 反爬与容错
| 问题 | 方案 |
|------|------|
| Wikipedia 被墙 | fallback web-agent 代理 |
| 百度百科 403 | Playwright 浏览器 → 搜索页降级 |
| 国博 JS 渲染 | Playwright 等待 networkidle |
| 任一源失败 | 标记 ⚠️，不阻塞 |

## 注意事项
- 百度百科优先 Playwright，不反复 web_fetch 硬怼
- 每次采集间隔 ≥2 秒
- 仅用于个人学习研究
