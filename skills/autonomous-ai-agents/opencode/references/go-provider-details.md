# OpenCode Go Provider Details

Gathered from opencode.ai/docs/go and opencode.ai/go (Jun 21, 2026).

## Usage Limits

| Period | Dollar Cap | Purpose |
|--------|-----------|---------|
| 5 hours | $12 | Short-burst protection |
| Weekly | $30 | Steady-use envelope |
| Monthly | $60 | Full subscription budget |

## Estimated Requests per Model

Based on typical agent usage patterns (~750 input + ~82K cache + ~290 output tokens per request for DSV4P):

| Model | Per 5h | Per Week | Per Month |
|-------|--------|----------|-----------|
| GLM-5.2 | 880 | 2,150 | 4,300 |
| GLM-5.1 | 880 | 2,150 | 4,300 |
| Kimi K2.6 | 1,150 | 2,880 | 5,750 |
| Kimi K2.7 Code | 1,350 | 4,630 | 9,250 |
| MiMo-V2.5 | 30,100 | 75,200 | 150,400 |
| MiMo-V2.5-Pro | 3,250 | 8,150 | 16,300 |
| MiniMax M3 | 3,200 | 8,000 | 16,000 |
| MiniMax M2.7 | 3,400 | 8,500 | 17,000 |
| Qwen3.7 Max | 950 | 2,390 | 4,770 |
| Qwen3.7 Plus | 4,300 | 10,800 | 21,600 |
| Qwen3.6 Plus | 3,300 | 8,200 | 16,300 |
| DeepSeek V4 Pro | 3,450 | 8,550 | 17,150 |
| DeepSeek V4 Flash | 31,650 | 79,050 | 158,150 |

## Per-Token Pricing (USD per 1M tokens)

| Model | Input | Output | Cache Read | Cache Write |
|-------|-------|--------|------------|-------------|
| GLM-5.2 | $1.40 | $4.40 | $0.26 | - |
| GLM-5.1 | $1.40 | $4.40 | $0.26 | - |
| Kimi K2.7 Code | $0.95 | $4.00 | $0.19 | - |
| Kimi K2.6 | $0.95 | $4.00 | $0.16 | - |
| MiMo V2.5 | $0.14 | $0.28 | $0.0028 | - |
| MiMo V2.5 Pro | $1.74 | $3.48 | $0.0145 | - |
| MiniMax M3 | $0.30 | $1.20 | $0.06 | - |
| MiniMax M2.7 | $0.30 | $1.20 | $0.06 | $0.375 |
| Qwen3.7 Max | $2.50 | $7.50 | $0.50 | $3.125 |
| Qwen3.7 Plus (≤256K) | $0.40 | $1.60 | $0.04 | $0.50 |
| Qwen3.7 Plus (>256K) | $1.20 | $4.80 | $0.12 | $1.50 |
| Qwen3.6 Plus (≤256K) | $0.50 | $3.00 | $0.05 | $0.625 |
| Qwen3.6 Plus (>256K) | $2.00 | $6.00 | $0.20 | $2.50 |
| DeepSeek V4 Pro | $1.74 | $3.48 | $0.0145 | - |
| DeepSeek V4 Flash | $0.14 | $0.28 | $0.0028 | - |

## API Endpoints

All OpenAI-format models:
`https://opencode.ai/zen/go/v1/chat/completions`

All Anthropic-format models:
`https://opencode.ai/zen/go/v1/messages`

Model list endpoint:
`https://opencode.ai/zen/go/v1/models`

## Typical Agent Token Patterns (used for estimate calculation)

| Model | Input | Cached | Output |
|-------|-------|--------|--------|
| GLM-5.2/5.1 | 700 | 52,000 | 150 |
| Kimi K2.7/K2.6 | 870 | 55,000 | 200 |
| DeepSeek V4 Pro | 750 | 82,000 | 290 |
| DeepSeek V4 Flash | 790 | 68,000 | 280 |
| MiMo-V2.5 | 830 | 71,500 | 295 |
| MiMo-V2.5-Pro | 790 | 86,000 | 305 |
| MiniMax M3 | 510 | 56,000 | 190 |
| MiniMax M2.7 | 300 | 55,000 | 125 |
| Qwen3.7 Max | 420 | 66,000 | 200 |
| Qwen3.7 Plus | 500 | 57,000 | 190 |
| Qwen3.6 Plus | 500 | 57,000 | 190 |

## Notes

- Over-limit requests fall back to free models unless "Use balance" is enabled in the Zen console.
- MiniMax M3 had a limited-time 3x usage promotion (Jun 2026).
- EACH model has its own rate limits — switching models resets the 5h counter.
- "7 months ago" and similar duration-based content in the reference denotes the age of the data at time of capture; verify against live docs.
