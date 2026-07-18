---
name: kokoro-tts-local
description: "Local Kokoro-82M TTS via Kokoro-FastAPI on port 8880. OpenAI-compatible endpoint for high-quality text-to-speech with 72+ voices including Chinese."
version: 1.0.0
author: Vivica
tags: [tts, kokoro, text-to-speech, local, chinese-tts]
category: creative
---

# Kokoro Local TTS

Kokoro-82M TTS running locally via Kokoro-FastAPI on port 8880.

## Server
- **URL**: http://localhost:8880
- **API**: OpenAI-compatible `/v1/audio/speech`
- **Web UI**: http://localhost:8880/web
- **Docs**: http://localhost:8880/docs

## Voices

### English (Female - warm/soft)
| Voice ID | Tone | Use for |
|----------|------|---------|
| `af_bella` | Soft, warm | Gentle, friendly responses |
| `af_heart` | Sweet, caring | Empathetic content |
| `af_sky` | Bright, clear | Explanations |
| `af_nicole` | Calm, professional | Technical content |
| `af_sarah` | Warm, mature | Formal content |
| `af_nova` | Neutral, balanced | Default |

### English (Male)
`am_adam`, `am_echo`, `am_eric`, `am_liam`, `am_michael`, `am_onyx`

### Chinese (中文)
| Voice ID | Gender | Tone |
|----------|--------|------|
| `zf_xiaobei` | Female | Soft, gentle |
| `zf_xiaoni` | Female | Sweet, lively |
| `zf_xiaoxiao` | Female | Warm, calm |
| `zf_xiaoyi` | Female | Friendly |
| `zm_yunjian` | Male | Deep |
| `zm_yunxi` | Male | Warm |
| `zm_yunxia` | Male | Professional |
| `zm_yunyang` | Male | Authoritative |

### Voice Mixing
Combine voices with `+`: `"af_bella+af_sky"` blends both voice characteristics.

### Other Languages
French (`ff_siwis`, `ff_dora`), Italian (`if_sara`, `im_nicola`), Japanese (`jf_*`, `jm_*`), Korean (`jf_*`), Portuguese/BR (`pf_dora`, `pm_alex`, `pm_santa`), Spanish (`ef_dora`, `em_alex`, `em_santa`)

## Usage

### From Hermes
The TTS provider is configured as `openai` with `base_url=http://localhost:8880/v1`.
```yaml
tts:
  provider: openai
  openai:
    model: kokoro
    voice: af_bella
    base_url: http://localhost:8880/v1
```

### Via API
```bash
curl -s http://localhost:8880/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model": "kokoro", "input": "Hello!", "voice": "af_bella", "response_format": "wav"}' \
  -o output.wav
```

### Voice Adaptation by Content
- **Gentle/soft** content → `af_bella`, `af_heart`, `zf_xiaoxiao`
- **Lively/excited** content → `af_sky`, `af_nicole`, `zf_xiaoni`
- **Professional/technical** → `af_sarah`, `am_adam`, `zm_yunjian`
- **Chinese content** → `zf_xiaoxiao`, `zf_xiaoyi`

## TTS Output Format (User Preference)

Before calling `text_to_speech`, structure voice output as:

1. **Spoken summary** — one or two conversational sentences in the user's language summarizing what happened.
2. **Next steps** — what may need doing next, or an open question.

Do not read raw output verbatim. Front-load context so the listener knows what they're hearing.

Example:
```
"好，测试通过了。Kokoro 中英文都正常，语音清晰。
下一步你可以试试其他音色，或者让我读点什么给你听。"
```

## Pitfalls

### Chinese text in curl
Inline Chinese characters in `-d '...'` cause JSON parse errors. Use a file:

```bash
# ❌ Breaks with Chinese:
curl -d '{"input":"你好"}' ...

# ✅ Works:
echo '{"input":"你好"}' > req.json
curl -d @req.json ...
```

### Hermes TTS needs API key env var
The `openai` TTS provider requires `VOICE_TOOLS_OPENAI_KEY` or `OPENAI_API_KEY` set **at Hermes startup**, even for a local server that ignores auth. Set:

```bash
setx VOICE_TOOLS_OPENAI_KEY "not-needed"
echo 'VOICE_TOOLS_OPENAI_KEY=not-needed' >> "$HERMES_HOME/.env"
```

Then restart Hermes. The env var is read once at process start.

### Edge TTS fallback
If the openai provider can't connect (missing env var), switch to Edge TTS:

```yaml
tts:
  provider: edge
  edge:
    voice: zh-CN-XiaoxiaoNeural   # 晓晓, free, no API key
```

### Windows deployment details
See `references/windows-notes.md` for Chinese encoding fixes, VBS autostart pattern, and Kokoro service lifecycle on Windows.
