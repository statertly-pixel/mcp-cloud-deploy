---
name: self-evolve
description: "Meta-skill for self-evolution: capture interactions, distill learning points, review periodically"
version: 1.0.0
author: Reasonix Migrated
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [learning, evolution, meta, memory]
category: ai
    source: reasonix-migration
---
# Skill: self-evolve — 自我进化

元技能：每次知识交互后，把「学到了什么」写入记忆库，形成持续学习闭环。

## 触发条件

- `knowledge-query` 或 `price-compare` 完成后自动触发
- 用户纠正错误回答时
- 用户提供新事实信息时
- 每 5 次对话后触发复盘
- 用户说「记住这个」「记录一下」

## 用法

```
/self-evolve <action: capture|review|upgrade|stats>
```

## 知识库路径

进化知识存储在 workspace 的 `knowledge/evolved/` 目录下。

## 行为步骤

### 1. 捕获（capture）

知识检索或比价查询完成后：

**提取学习点**：
1. 用户问了什么？
2. Agent 答了什么？
3. 用户满意/纠正了吗？
4. 从外部获取了什么新信息？

**存储**：
```bash
memorix memory store \
  --text "evolved:<主题> | query:<问题> | answer:<摘要> | satisfaction:<yes|no|corrected> | source:<wiki|baike|museum|web|user>" \
  --title "evolve-<主题>"
```

**分级**：
| 重要性 | 条件 | 动作 |
|--------|------|------|
| ⭐ 低 | 普通查询，无反馈 | memorix 存储 |
| ⭐⭐ 中 | 用户表示有用 | memorix + 标记 |
| ⭐⭐⭐ 高 | 用户纠正/独有信息 | memorix + 写入 `./knowledge/evolved/<主题>.md` |

### 2. 复盘（review）

每 5 次对话后触发：

1. `memorix recent --limit 20` 获取近期记忆
2. 按主题聚类，同主题合并
3. 矛盾信息标注「待验证」
4. similarity > 0.8 去重（保留 importance 高的）
5. 生成复盘报告

### 3. 升级（upgrade）

高价值记忆 → 持久规则：
- 同一知识点被查 ≥3 次
- importance ≥ 0.8
- 用户明确说「记住」

动作：写入 `./knowledge/evolved/<主题>.md` + 更新 memorix importance

### 4. 统计（stats）

```
🧬 知识库进化状态
━━━━━━━━━━━━━━━━━━━━━━━━━━━
总进化记忆：<N> 条
⭐ 低 / ⭐⭐ 中 / ⭐⭐⭐ 高：<L>/<M>/<H> 条
知识盲区：<列表>
━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

## 进化闭环

```
用户提问 → knowledge-query → 返回答案
    ↓                           ↓
用户反馈                  self-evolve capture
    ↓                           ↓
memorix 记忆 ←────────── 提炼学习点
    ↓
每 5 轮 → review → 去重合并
    ↓
高价值 → upgrade → 持久规则
    ↓
下次查询 → 优先命中进化知识
```

## 注意事项
- 进化记忆与原始知识库分开存储（evolved/ 目录）
- 用户纠正信息优先级 > 外部采集
- 不覆盖用户隐私/偏好（用药、家庭等）
- 矛盾信息保留两条标注差异，由用户裁决
