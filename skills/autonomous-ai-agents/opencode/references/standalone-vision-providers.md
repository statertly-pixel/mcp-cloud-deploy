# Standalone Vision Providers (Outside Go/Coding Plan)

When you need image recognition to complement a non-vision main model (e.g. DeepSeek V4) and do NOT want to subscribe to OpenCode Go or another coding plan, these standalone API vision models offer the best price-performance ratio.

## Top Pick: Qwen-VL (阿里云百炼 / DashScope)

Best balance of cost, quality, and ease of integration.

### Models & Pricing

| Model | Input ¥/1M tokens | Output ¥/1M tokens | Note |
|-------|-------------------|--------------------|------|
| Qwen-VL-Plus | ¥0.003/1k (= ¥3/1M) | ¥0.006/1k (= ¥6/1M) | Cheap, good for most tasks |
| Qwen-VL-Max | ¥0.02/1k (= ¥20/1M) | ¥0.06/1k (= ¥60/1M) | Higher quality, pricier |

- OpenAI-compatible API format
- New users get free trial tokens
- Good Chinese/English bilingual support

### Integration: Config in Hermes

```yaml
auxiliary:
  vision:
    provider: custom   # or 'dashscope' if Hermes supports it natively
    model: qwen-vl-plus
    base_url: https://dashscope.aliyuncs.com/compatible-mode/v1
    api_key: sk-<your-dashscope-key>
```

Or via CLI:
```bash
hermes config set auxiliary.vision.provider custom
hermes config set auxiliary.vision.model qwen-vl-plus
hermes config set auxiliary.vision.base_url https://dashscope.aliyuncs.com/compatible-mode/v1
# Put sk-xxx in ~/.hermes/.env as CUSTOM_API_KEY
```

### Quick Test

Once configured, test with:
```
vision_analyze(image_url="path/to/test.jpg", question="Describe this image")
```

## Alternative: GLM-4V (智谱)

| Model | Input ¥/1M tokens | Output ¥/1M tokens |
|-------|-------------------|--------------------|
| GLM-4V (vision) | ~¥5/1M | ~¥10-20/1M |
| GLM-4V-Flash | Free | Free |

- Stable, well-documented
- Flash tier is free but may have rate limits
- API: `https://open.bigmodel.cn/api/paas/v4/`

## Alternative: MiniMax Vision (MiniMax M2.7 / M3)

| Model | Input ¥/1M tokens | Output ¥/1M tokens |
|-------|-------------------|--------------------|
| MiniMax M2.7/M3 | ~¥2/1M | ~¥7-8/1M |

- Supports vision natively
- Anthropic-format API for some models
- Moderate pricing

## Summary: When to Choose What

| Use Case | Recommended Model | Rationale |
|----------|------------------|-----------|
| Budget-first, general vision | Qwen-VL-Plus | Cheapest, good quality |
| Need higher accuracy | Qwen-VL-Max | Better but still affordable |
| Want free tier first | GLM-4V-Flash | Free, works for light use |
| Prefer Chinese ecosystem | Qwen-VL (DashScope) | Best CN support |

## Notes

- Prices verified Jun 2026. Check provider pages for updates.
- Vision models charge per image based on image resolution (counted as tokens).
- All listed providers offer OpenAI-compatible or adapter-compatible APIs.
- For heavy production use, consider Go Coding Plan ($10/mo bundled) vs pay-per-use pricing.
