# Gemini 辅助任务批量迁移记录

2026-06-21 实际迁移操作记录。将所有 `auto` 的 auxiliary 任务从主模型（DeepSeek V4 Flash）迁移到 Gemini，预计节省主模型 token 消耗 30-50%。

## 最终配置映射

### 需推理的任务 → Gemini 2.5 Flash-Lite

| 任务 | 作用 | 原状态 | 现状态 |
|------|------|--------|--------|
| compression | 上下文压缩（省 token 大头） | auto → DS4 | Gemini 2.5 Flash-Lite |
| web_extract | 外网页面内容提取 | Gemini (已配) | 不动 |
| approval | 危险命令审批 | auto → DS4 | Gemini 2.5 Flash-Lite |
| triage_specifier | 请求分类 | auto → DS4 | Gemini 2.5 Flash-Lite |
| skills_hub | 技能搜索 | auto → DS4 | Gemini 2.5 Flash-Lite |
| curator | 技能自动维护 | auto → DS4 | Gemini 2.5 Flash-Lite |
| mcp | MCP 工具解析 | auto → DS4 | Gemini 2.5 Flash-Lite |
| kanban_decomposer | 任务分解 | auto → DS4 | Gemini 2.5 Flash-Lite |

### 无脑轻量任务 → Gemini 2.0 Flash-Lite

| 任务 | 作用 | 原状态 | 现状态 |
|------|------|--------|--------|
| title_generation | 会话标题 | auto → DS4 | Gemini 2.0 Flash-Lite |
| tts_audio_tags | 语音标签 | auto → DS4 | Gemini 2.0 Flash-Lite |
| profile_describer | 描述生成 | auto → DS4 | Gemini 2.0 Flash-Lite |
| monitor | 监控 | auto → DS4 | Gemini 2.0 Flash-Lite |

### 不动

| 任务 | 说明 |
|------|------|
| vision | 保持 Qwen3-VL Flash（DashScope custom provider） |

## 迁移命令（逐条执行）

```bash
# 批量：需推理的任务
for task in compression approval triage_specifier skills_hub curator mcp kanban_decomposer; do
  hermes config set "auxiliary.${task}.provider" gemini
  hermes config set "auxiliary.${task}.model" gemini-2.5-flash-lite
  hermes config set "auxiliary.${task}.base_url" https://generativelanguage.googleapis.com/v1beta
done

# 批量：轻量任务
for task in title_generation tts_audio_tags profile_describer monitor; do
  hermes config set "auxiliary.${task}.provider" gemini
  hermes config set "auxiliary.${task}.model" gemini-2.0-flash-lite
  hermes config set "auxiliary.${task}.base_url" https://generativelanguage.googleapis.com/v1beta
done
```

## Fallback 链（主模型）

主模型 DeepSeek V4 Flash 失败时自动切换：

1. Gemini 2.5 Flash-Lite
2. Gemini 2.0 Flash-Lite

```yaml
fallback_providers:
  - provider: gemini
    model: gemini-2.5-flash-lite
    base_url: https://generativelanguage.googleapis.com/v1beta
  - provider: gemini
    model: gemini-2.0-flash-lite
    base_url: https://generativelanguage.googleapis.com/v1beta
```

## 配额耗尽后备方案

Auxiliary 任务没有内置 fallback 链。当 Gemini 免费层配额（60 RPM）耗尽时，手动单任务切到 DashScope Qwen3：

```bash
# 示例：compression 切到 Qwen3-30B
hermes config set auxiliary.compression.provider custom
hermes config set auxiliary.compression.model qwen3-30b
hermes config set auxiliary.compression.base_url https://dashscope.aliyuncs.com/compatible-mode/v1
# API key 复用 vision 已有的，或单独设置
hermes config set auxiliary.compression.api_key 'sk-you...-key'

# 轻量任务切到 Qwen3-Flash（更便宜）
hermes config set auxiliary.title_generation.provider custom
hermes config set auxiliary.title_generation.model qwen3-flash
hermes config set auxiliary.title_generation.base_url https://dashscope.aliyuncs.com/compatible-mode/v1
```

## 验证

```bash
# 检查所有 Gemini 配置
grep -A 2 "provider: gemini" "$USERPROFILE/AppData/Local/hermes/config.yaml"

# 验证 fallback 链
hermes fallback list
```

## 预期节省效果

| 场景 | 日均费用 | 月费用 |
|------|---------|-------|
| 不优化（DS4 全包） | ¥13/天 | ¥390/月 |
| 迁移后（省 30%） | ¥9/天 | ¥273/月 |
| 迁移后（省 40%） | ¥7.8/天 | ¥234/月 |

实际节省取决于 compression 频率（压缩是消耗 token 大头）和 approval 调用次数。
