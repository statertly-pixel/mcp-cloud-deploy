# SiliconFlow + Qwen3-Omni-Captioner Vision Setup (Concrete Example)

Configured on 2026-06-21 for Hermes on Windows.

## Context

DeepSeek V4 models (Flash and Pro) do not support vision/image recognition. A separate vision provider was needed. The user had a SiliconFlow API key and chose to use Qwen3-Omni-30B-A3B-Captioner for general image description.

## Config Applied

```bash
hermes config set auxiliary.vision.provider custom
hermes config set auxiliary.vision.base_url https://api.siliconflow.cn/v1
hermes config set auxiliary.vision.model Qwen/Qwen3-Omni-30B-A3B-Captioner
hermes config set auxiliary.vision.api_key '<siliconflow-api-key>'
```

## Model Selection Rationale

Four vision-capable models were tested on SiliconFlow:

| Model | Works? | Type | Notes |
|-------|--------|------|-------|
| Qwen/Qwen3-Omni-30B-A3B-Captioner | Yes | General captioning | Best all-rounder, describes scenes/objects/people |
| deepseek-ai/DeepSeek-OCR | No (Pro tier) | OCR only | Specialized for text extraction |
| nex-agi/Nex-N2-Pro | No (Pro tier) | General vision | Requires higher-tier key |
| PaddlePaddle/PaddleOCR-VL-1.5 | No (Pro tier) | OCR+VL | Requires higher-tier key |

The Qwen3-Omni-Captioner was selected because:
- It's designed for general image description (captioning), exactly matching the need to supplement DeepSeek's missing vision
- The A3B MoE architecture (30B total, 3B active) is efficient
- It worked with the user's existing SiliconFlow key (no Pro tier needed)

## Test Image

The user's desktop image (`IMG_20260613_202505.jpg`, 843KB, ~1.1MB base64) described:
- A young East Asian man with long dark wavy hair, round clear-framed glasses
- In a bathroom with concrete/tile walls
- Holding a white smartphone with translucent brown case
- Behind: a reflective glass-paneled door

The model produced detailed, accurate descriptions across all observable elements.
