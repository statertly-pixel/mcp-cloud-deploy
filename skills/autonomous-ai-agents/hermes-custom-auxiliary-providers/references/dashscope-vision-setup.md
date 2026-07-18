# DashScope + qwen3-vl-flash Vision Setup (Concrete Example)

Configured on 2026-06-21 for Hermes on Windows (user: Guo Yidi).

## Context

User switched from SiliconFlow to Alibaba DashScope for the auxiliary vision provider.
DeepSeek V4 models lack vision; DashScope's qwen3-vl-flash fills the gap at minimal cost.

## Models Tested

| Model | Price (input/1k tokens) | Result |
|-------|------------------------|--------|
| qwen3-vl-flash | ~¥0.003 | Works, fast, good quality |
| qwen3-vl-plus | ~¥0.01 | Works, slightly better quality |

Both passed the test image (mirror selfie in bathroom, person with glasses + phone). qwen3-vl-flash was chosen for cost reasons.

## Config Applied

```bash
hermes config set auxiliary.vision.model qwen3-vl-flash
hermes config set auxiliary.vision.base_url https://dashscope.aliyuncs.com/compatible-mode/v1
hermes config set auxiliary.vision.provider custom
hermes config set auxiliary.vision.api_key '<dashscope-api-key>'
```

## API Key Details

- Format: `sk-` prefix, ~116 characters
- Contains letters, digits, dots, hyphens (JWT-like structure)
- Must authenticate with `Bearer` scheme
- Key must be typed directly in terminal command strings; the `***` in output is a display-time redaction, not a substitution mechanism

## Verification

After restarting the session (`/reset`), `vision_analyze` tool should use DashScope's qwen3-vl-flash for image analysis.
