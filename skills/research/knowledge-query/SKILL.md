---
name: knowledge-query
description: "Knowledge base RAG retrieval with auto-fallback crawl"
version: 1.0.0
author: Reasonix Migrated
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [knowledge, rag, search, retrieval]
category: research
    source: reasonix-migration
---
# Skill: knowledge-query — 知识库检索 (RAG)

当需要知识类信息时自动触发，检索本地知识库（文件系统 grep + memorix），返回带来源的结构化回答。

## 触发条件

- 用户问「XXX是什么」「XXX的历史」「查一下XXX」
- 任何事实性知识问题，优先检索本地知识库
- **建议设为 model-invoked**：Agent 判断需知识时自动调用

## 用法

```
/knowledge-query <查询内容>
```

## 知识库路径

知识文件存储在 workspace 的 `knowledge/` 目录下。

## 行为步骤

### 1. 理解查询意图
提取核心关键词（实体名、概念、时间等）。

### 2. 文件系统检索（主要）

```bash
grep -ril "<关键词>" ./knowledge/ --include="*.md"
```

然后 `read_file` 读取匹配文件。

**检索优先级**：baike/ → wiki/ → national-museum/

### 3. memorix 辅助检索

```bash
memorix memory search --query "<关键词>" --limit 5
```

> memorix BM25 中文分词有限，作为辅助手段。

### 4. 组装结构化回答

```
📖 知识检索结果
━━━━━━━━━━━━━━━━━━━━━━━━━━━
【核心摘要】<2-3 句概括>

🔹 百度百科：<段落>
🔹 Wikipedia：<段落>
🔹 国家博物馆：<藏品信息>

📎 来源：本地知识库 | 检索时间：<ISO>
```

### 5. 未命中时自动采集

若本地无结果：
1. 告知「本地知识库暂无相关信息」
2. **自动触发 `/knowledge-crawler <主题词> --source all`**
3. 采集完成后重新检索并回答

### 6. 记录查询日志

```bash
memorix memory store --text "query:<查询词> hit:<命中数>" --title "query-log"
```

## 检索策略

| 场景 | 策略 |
|------|------|
| 精确实体 | 文件名匹配 → grep |
| 概念主题 | grep 全文 → memorix |
| 多关键词 | grep 多词 → 交集过滤 |

## 注意事项
- 结果 ≤3 条全读；>3 条取前 3
- 始终标明来源（百度/Wiki/国博）
- 不编造知识库中不存在的信息
- 信息矛盾时标注「来源差异」
