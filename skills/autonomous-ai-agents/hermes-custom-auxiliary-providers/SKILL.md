---
name: hermes-custom-auxiliary-providers
description: "Configure Hermes auxiliary tasks (vision, compression, web_extract) with custom API providers or native built-in providers (Gemini, etc.), plus fallback provider chains."
version: 1.3.0
author: Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [hermes, configuration, vision, providers, auxiliary]
    related_skills: [hermes-agent, hermes-windows-setup]
category: autonomous-ai-agents
---

# Hermes Custom Auxiliary Providers

Configure Hermes auxiliary tasks (vision, compression, web_extract, skills_hub, approval, etc.) with non-standard API providers that aren't built-in.

## When to Use

- Your main model (e.g. DeepSeek) lacks vision/multimodal support and you need a separate vision API
- You want to route different auxiliary tasks (vision, compression, summarization) to different cheaper/faster models
- You need to offload web extraction (GitHub, YouTube, Google pages) to a model better suited for external content, keeping your main model for reasoning
- You're using a China-based provider like SiliconFlow, DashScope (Alibaba), Zhipu, or MiniMax for auxiliary tasks
- You have a custom/self-hosted endpoint that serves an OpenAI-compatible API
- You want to use a native built-in provider (like `gemini` or `anthropic`) for auxiliary tasks instead of a `custom` endpoint

## Procedure

### 1. Identify the auxiliary task to configure

Common auxiliary tasks:
- `auxiliary.vision` — image analysis (vision_analyze tool)
- `auxiliary.compression` — context compression
- `auxiliary.web_extract` — web page content extraction
- `auxiliary.skills_hub` — skill hub searches
- `auxiliary.approval` — smart command approval

### 2. Configure via CLI

```bash
# Set provider to "custom" (tells Hermes to use the explicit base_url + api_key)
hermes config set auxiliary.vision.provider custom

# Set the model name as the provider's API expects it
hermes config set auxiliary.vision.model Qwen/Qwen3-Omni-30B-A3B-Captioner

# Set the API base URL (OpenAI-compatible endpoint)
hermes config set auxiliary.vision.base_url https://api.siliconflow.cn/v1

# Set the API key (stored in config.yaml)
hermes config set auxiliary.vision.api_key 'your-api-key-here'
```

The same pattern works for other auxiliary tasks:
```bash
hermes config set auxiliary.compression.provider custom
hermes config set auxiliary.compression.model your-model-name
hermes config set auxiliary.compression.base_url https://your-api-endpoint/v1
hermes config set auxiliary.compression.api_key 'your-api-key'
```

### 3. Discover available models (optional)

List models on the provider to find the right model ID:

```bash
# SiliconFlow
curl -s https://api.siliconflow.cn/v1/models | python3 -c "import sys,json;[print(m['id']) for m in json.load(sys.stdin)['data']]"

# DashScope
curl -s -H "Authorization: Bearer YOUR_KEY" https://dashscope.aliyuncs.com/compatible-mode/v1/models | python3 -c "import sys,json;[print(m['id']) for m in json.load(sys.stdin)['data']]"
```

### 4. Test the connection

Verify the provider works with a direct API call before configuring:

```bash
# For vision: send a base64-encoded image
python3 -c "
import requests, json, base64
key = 'your-api-key'
img_path = r'C:\path\to\test.jpg'
with open(img_path, 'rb') as f:
    b64 = base64.b64encode(f.read()).decode()
data_url = 'data:image/jpeg;base64,' + b64
r = requests.post('https://api.siliconflow.cn/v1/chat/completions',
    headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'},
    json={'model': 'Qwen/Qwen3-Omni-30B-A3B-Captioner',
        'messages': [{'role': 'user', 'content': [
            {'type': 'text', 'text': 'Describe this image'},
            {'type': 'image_url', 'image_url': {'url': data_url}}
        ]}], 'max_tokens': 200}, timeout=60)
print(r.json()['choices'][0]['message']['content'] if r.ok else r.text)
"
```

### 5. Restart session

Config changes only take effect on session restart:
- CLI: exit and relaunch `hermes`, or `/reset`
- Gateway: `/restart`

## Common Custom Providers

### SiliconFlow (硅基流动)
- Base URL: `https://api.siliconflow.cn/v1`
- OpenAI-compatible chat completions API
- Supports Qwen, DeepSeek, GLM, MiniMax, and many other models
- API key access varies per model (some require Pro tier)
- Tested working models for vision: `Qwen/Qwen3-Omni-30B-A3B-Captioner`
- Models that require higher-tier key: `deepseek-ai/DeepSeek-OCR`, `nex-agi/Nex-N2-Pro`, `PaddlePaddle/PaddleOCR-VL-1.5`

### Alibaba DashScope (阿里云百炼)
- Base URL: `https://dashscope.aliyuncs.com/compatible-mode/v1`
- OpenAI-compatible chat completions API
- **Cheapest vision model**: `qwen3-vl-flash` (~¥0.003/1k input tokens) — fast, decent quality for general image description
- Mid-range: `qwen3-vl-plus` (~¥0.01/1k tokens) — better quality, slightly more expensive
- Strongest: `qwen-vl-max` — most capable but most expensive
- OCR-focused: `qwen-vl-ocr` — specialized for text extraction
- Key format: `sk-` prefix, typically ~116 chars; supports Bearer auth
- API key must be tested with `POST /v1/chat/completions`, not just `GET /v1/models`

## Available Vision Models (as of 2026-06)

**SiliconFlow:**
- `Qwen/Qwen3-Omni-30B-A3B-Captioner` (general captioning, works with standard key)
- `deepseek-ai/DeepSeek-OCR` (OCR only, requires Pro tier)
- `nex-agi/Nex-N2-Pro` (requires Pro tier)
- `PaddlePaddle/PaddleOCR-VL-1.5` (requires Pro tier)

**DashScope:**
- `qwen3-vl-flash` (cheapest, recommended for budget setups)
- `qwen3-vl-plus` (better quality)
- `qwen-vl-max` (best quality)
- `qwen-vl-ocr` (text extraction)

## Native Provider Models

Not all auxiliary tasks need `provider: custom`. Hermes has built-in native providers that can be used directly.

### Gemini (Google) — Bulk Migration Pattern

Use the native `gemini` provider when Hermes already supports it. The API key is read from `GOOGLE_API_KEY` or `GEMINI_API_KEY` in `~/.hermes/.env`; the `api_key` field in config stays empty.

#### Model Tier Guidance

| Tier | Models | Best For | Cost |
|------|--------|----------|------|
| Lite (trivial) | `gemini-2.0-flash-lite` | title_generation, tts_audio_tags, profile_describer, monitor | Almost free, generous free quota |
| Lite (reasoning) | `gemini-2.5-flash-lite` | compression, approval, triage_specifier, skills_hub, curator, mcp, kanban_decomposer, web_extract | Very cheap, good balance |
| Mid | `gemini-2.5-flash` / `gemini-3.1-flash-lite` | Heavier classification / decomposition | Slightly more, but faster |

#### Bulk Config: All Auxiliary Tasks to Gemini

When migrating many tasks at once from `auto` (which defaults to the main model) to Gemini:

```bash
# --- Tasks needing reasoning (Gemini 2.5 Flash-Lite) ---
for task in compression web_extract approval triage_specifier skills_hub curator mcp kanban_decomposer; do
  hermes config set "auxiliary.${task}.provider" gemini
  hermes config set "auxiliary.${task}.model" gemini-2.5-flash-lite
  hermes config set "auxiliary.${task}.base_url" https://generativelanguage.googleapis.com/v1beta
done

# --- Trivial tasks (Gemini 2.0 Flash-Lite, cheaper) ---
for task in title_generation tts_audio_tags profile_describer monitor; do
  hermes config set "auxiliary.${task}.provider" gemini
  hermes config set "auxiliary.${task}.model" gemini-2.0-flash-lite
  hermes config set "auxiliary.${task}.base_url" https://generativelanguage.googleapis.com/v1beta
done
```

Config effect (config.yaml):
```yaml
auxiliary:
  compression:
    provider: gemini
    model: gemini-2.5-flash-lite
    base_url: https://generativelanguage.googleapis.com/v1beta
  title_generation:
    provider: gemini
    model: gemini-2.0-flash-lite
    base_url: https://generativelanguage.googleapis.com/v1beta
  # ... same pattern for remaining tasks
```

**Why this matters:** Before migration, all `auto` tasks silently use the main model (e.g. DeepSeek), burning its quota on compression, title generation, approval checks, etc. Moving these to Gemini can reduce main model token consumption by 30-50%.

#### Qwen3/DashScope as Gemini Capacity Fallback

Auxiliary tasks do NOT support built-in fallback chains (unlike the main model). When Gemini hits free-tier rate limits (429), swap the affected task to DashScope's Qwen3 series manually:

| Original (Gemini) | Swap target (DashScope) |
|-------------------|------------------------|
| compression / kanban_decomposer | `qwen3-30b` (needs reasoning) |
| approval / triage / skills_hub | `qwen3-flash` (lightweight) |
| title_generation / monitor | `qwen3-flash` (trivial) |

```bash
# Swap a single task to Qwen fallback
hermes config set auxiliary.compression.provider custom
hermes config set auxiliary.compression.model qwen3-30b
hermes config set auxiliary.compression.base_url https://dashscope.aliyuncs.com/compatible-mode/v1
# api_key is already set from vision config — reuse it, or add if missing
hermes config set auxiliary.compression.api_key 'sk-your-dashscope-key'
```

**Prerequisite:** A DashScope (Alibaba Cloud) API key with at least one Qwen3 model accessible, already configured under `auxiliary.vision` or ready to add as a `custom` provider.

#### Verification

After bulk migration, confirm all tasks are on Gemini:

```bash
grep -A 2 "provider: gemini" "$USERPROFILE/AppData/Local/hermes/config.yaml"
```

Each task should show `provider: gemini` with its assigned model. After session restart (`/reset` or exit+relaunch), the changes take effect. Running `hermes fallback list` confirms the primary<->fallback chain (this is for the main model, not auxiliary).

### Fallback Provider Chains

When the primary model fails (rate limit, 5xx, auth), Hermes can fall back to other providers. Configure via CLI or direct YAML edit.

```bash
hermes fallback add   # interactive picker
hermes fallback list  # view current chain
```

Chain format in config.yaml:

```yaml
fallback_providers:
  - provider: gemini
    model: gemini-2.5-flash-lite
    base_url: https://generativelanguage.googleapis.com/v1beta
  - provider: gemini
    model: gemini-2.0-flash-lite
    base_url: https://generativelanguage.googleapis.com/v1beta
```

Each turn starts with the primary model. Fallback activates at most once per turn.

### Gemini-Specific Configuration Notes

See `references/gemini-web-extract-setup.md` for complete setup including:
- API key setup and testing
- Available model list (flash-lite, flash, pro, etc.)
- Free tier quotas and rate limits
- Flash-Lite not supporting systemInstruction
- Test commands for connectivity

See `references/gemini-auxiliary-bulk-setup.md` for the exact config commands, model mapping table, and swap targets used in a full auxiliary migration.

## Configuration Shape (config.yaml)

After configuration, the relevant section looks like:

```yaml
auxiliary:
  vision:
    provider: custom
    model: Qwen/Qwen3-Omni-30B-A3B-Captioner
    base_url: https://api.siliconflow.cn/v1
    api_key: 'sk-your-key-here'
    timeout: 120
    extra_body: {}
    download_timeout: 30
```

## Pitfalls

- **Session restart required** — `hermes config set` writes to config.yaml immediately but the running session doesn't reload it. Always restart after changing auxiliary providers.
- **Secret injection (`***`) is tool-specific** — The `***` placeholder is only replaced with the actual secret value in `terminal()` direct command arguments. It does NOT get replaced in `execute_code` Python strings, heredocs (`<< 'EOF'`), environment variables (`KEY='***' python3 ...`), or `write_file` file content. When testing, pass the API key directly in the terminal command string.
- **Not all models on a provider are accessible with the same key** — Test each model individually. Some providers restrict certain models to higher-tier keys (e.g., SiliconFlow requires "Pro" tier for some models).
- **A provider must support image URLs or base64** — If using image analysis, the provider's API must accept `data:image/...;base64,...` URLs in the OpenAI-compatible format.
- **SiliconFlow API keys must be testable with chat completions** — The `GET /v1/models` endpoint may return results even without proper auth, giving a false impression that the key works. Always test with a real `POST /v1/chat/completions` call.
- **DashScope models list can work while chat completions fail** — The `GET /v1/models` endpoint authenticates differently than `POST /v1/chat/completions`. Some keys may pass the models list check but fail on actual inference if the key has insufficient permissions or balance.
- **API key directly in terminal commands, not in heredocs/variables** — The `***` displayed in terminal output is a **display-time redaction** of the actual key text, not a replacement placeholder. You must type the full API key in the command string. Putting `***` in heredocs (`<< 'EOF'`), environment variables (`KEY='***'`), or file content will NOT be replaced — the literal string `***` will be used, which is invalid.

## Verification

After restarting the session, use the `vision_analyze` tool or check `/config` to confirm the settings are loaded. The `vision` toolset should appear as "enabled" under `hermes tools list`.
