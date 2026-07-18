# Gemini 作为 web_extract 辅助模型

Google Gemini 原生支持作为 Hermes auxiliary 任务的后端，尤其适合 web_extract（外网页面内容提取）。

## 适用场景

- 主模型（如 DeepSeek）不擅长或配额有限，需要将外网内容提取任务分流
- 需要访问 GitHub、YouTube、Google 等被屏蔽/限制的外网页面
- 需要一个备用的搜索/提取模型链

## 配置步骤

### 1. 设置 API Key

在 `~/.hermes/.env` 中添加：

```bash
GOOGLE_API_KEY=AIzaSy...
# 或
GEMINI_API_KEY=AIzaSy...  # 别名，二选一即可
```

Hermes 的 `gemini` 原生提供商会自动读取这两个变量。

### 2. 配置 web_extract

```bash
hermes config set auxiliary.web_extract.provider gemini
hermes config set auxiliary.web_extract.model gemini-2.5-flash-lite
hermes config set auxiliary.web_extract.base_url https://generativelanguage.googleapis.com/v1beta
```

效果（config.yaml）：

```yaml
auxiliary:
  web_extract:
    provider: gemini           # 使用原生 gemini 提供者，而非 custom
    model: gemini-2.5-flash-lite
    base_url: https://generativelanguage.googleapis.com/v1beta
    api_key: ''                # 留空，从 .env 读取
    timeout: 360
    extra_body: {}
```

### 3. 配置 Fallback 链（可选）

当主模型 DeepSeek 失败时自动回退到 Gemini：

```bash
# 通过 CLI 交互式添加
hermes fallback add

# 或直接编辑 config.yaml
```

config.yaml 中的效果：

```yaml
fallback_providers:
  - provider: gemini
    model: gemini-2.5-flash-lite
    base_url: https://generativelanguage.googleapis.com/v1beta
  - provider: gemini
    model: gemini-2.0-flash-lite
    base_url: https://generativelanguage.googleapis.com/v1beta
```

支持多条 fallback，按顺序尝试。

## 可用模型

通过 `GET /v1/models?key=YOUR_KEY` 可列出所有可用模型：

```bash
curl -s "https://generativelanguage.googleapis.com/v1/models?key=AIzaSy..." \
  | python3 -c "import json,sys;d=json.load(sys.stdin);[print(m['name'],m.get('description','')) for m in d.get('models',[])]"
```

常见可用模型（截至 2026-06）：

| 模型名 | 说明 | 限额 |
|--------|------|------|
| `gemini-2.5-flash-lite` | 稳定版，轻量快速 | 免费层配额 |
| `gemini-2.0-flash-lite` | 上一代轻量模型 | 免费层配额（可能更宽松） |
| `gemini-2.5-flash` | 中等规模多模态 | 免费层或需付费 |
| `gemini-2.5-pro` | 最强推理能力 | 需付费 |
| `gemini-3.1-flash-lite` | 最新轻量模型 | 免费层配额 |
| `gemini-3.5-flash` | 最新旗舰 | 需付费 |

## 注意事项

### 免费层限制
- 免费层 quota 非常低（每分钟/每天限制），不适合大量调用
- 当遇到 429 Too Many Requests 时，表示配额已耗尽
- 如需高频使用，需在 Google AI Studio 绑定 billing

### Flash-Lite 不支持 systemInstruction
`gemini-2.5-flash-lite` 等 Lite 模型不支持 `systemInstruction` 参数：
```
Invalid JSON payload received. Unknown name "systemInstruction"...
```
解决方法：不要在请求中带 system instruction，或者换用非 Lite 版本。

### API Endpoint
- **推荐**（原生 Gemini 适配器）：`https://generativelanguage.googleapis.com/v1beta`
- OpenAI 兼容：`https://generativelanguage.googleapis.com/v1beta/openai/`
- 优先使用原生端点，Hermes 会做消息格式转换

### 与 DeepSeek 配合

典型配置：
- **主模型**：DeepSeek v4 Flash（`custom` provider，`api.deepseek.com`）
- **web_extract**：Gemini 2.5 Flash-Lite（专门处理外网内容提取）
- **Fallback 链**：Gemini 2.5 Flash-Lite → 2.0 Flash-Lite（当主模型失败时）

这样 DeepSeek 负责推理和搜索规划，Gemini 负责抓取外网页面内容，各司其职。

## 测试命令

```bash
# 测试 Gemini API 联通性
curl -s -X POST "https://generativelanguage.googleapis.com/v1/models/gemini-2.5-flash-lite:generateContent?key=AIzaSy..." \
  -H "Content-Type: application/json" \
  -d '{"contents":[{"parts":[{"text":"Hello"}]}]}'

# 验证 fallback 链
hermes fallback list
```
