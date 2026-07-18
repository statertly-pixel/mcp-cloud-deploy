# Kokoro TTS on Windows — Deployment Notes

## Service Lifecycle

### Start Kokoro
```bat
C:\Users\state\Kokoro-FastAPI\start_kokoro.bat
```

### VBS Background Launch (Silent, No Window)
```vb
Set WshShell = CreateObject("WScript.Shell")
WshShell.Run "cmd /c ""C:\path\to\start_kokoro.bat""", 0, False
```

### Unified Startup Script (Nova + Kokoro)
`Nova-AI.vbs` in the Windows startup folder handles both services:

1. Probes port 8188 — if Nova not running, starts `start_nova.bat`
2. Waits 3s, probes port 8880 — if Kokoro not running, starts `start_kokoro.bat`

Both scripts have duplicate-instance detection via `curl` probe before launching.

### Pre-warm the model
First TTS call loads the model into GPU (~3s cold start). After warm-up, calls take ~0.2s.
Pre-warm at startup or right after service starts:

```bash
curl -s -X POST http://localhost:8880/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model":"kokoro","input":"预热","voice":"zf_xiaoxiao","response_format":"mp3"}' \
  -o nul
```

### Process isolation warning
**Never** use `taskkill /f /im python.exe` — it kills ALL Python processes (Nova + Kokoro + other tools).
Use targeted kills:
- Hermes background processes: `process(action='kill', session_id=...)`
- By PID: `taskkill /f /pid <PID>` after `netstat -ano | grep :8880`

## Port Conflicts

- **Nova**: port 8188
- **Kokoro**: port 8880

If another application occupies either port, change with `--port` flag in the respective `.bat`.

## Model Download

Kokoro model is auto-downloaded by:
```bash
python docker/scripts/download_model.py --output api/src/models/v1_0
```

Model files land in `api/src/models/v1_0/`. Size: ~300MB.

## Python Environment

- Uses `uv` (not pip) for dependency management
- Japanese TTS (`misaki[ja]`) removed due to `pyopenjtalk` C++ compilation requirement on Windows without MSVC Build Tools
- Works with English, Chinese, Korean, French, Spanish, Italian, Portuguese
- GPU mode uses PyTorch 2.8.0+cu126 (CUDA 12.6)

## Removing Japanese Dependency

Edit `pyproject.toml`:
```toml
# Before:
"misaki[en,ja,ko,zh]==0.9.4"
# After:
"misaki[en,ko,zh]==0.9.4"
```

This avoids the `pyopenjtalk` build failure on Windows without MSVC.

## Chinese Text Encoding

When passing Chinese text to the Kokoro API, raw UTF-8 in inline JSON strings can cause encoding errors depending on the shell. Always write the JSON to a temp file first:

```bash
# ❌ Inline Chinese breaks:
curl -d '{"input":"你好"}' ...

# ✅ File-based works:
echo '{"model":"kokoro","input":"你好","voice":"zf_xiaoxiao","response_format":"wav"}' > req.json
curl -d @req.json ...
```

## Hermes TTS Provider Configuration

### OpenAI provider → local Kokoro
```yaml
tts:
  provider: openai
  openai:
    model: kokoro
    voice: zf_xiaoxiao
    base_url: http://localhost:8880/v1
    api_key: not-needed
```

The `VOICE_TOOLS_OPENAI_KEY` env var must be set **before Hermes starts** (read-once at import time):
```bash
setx VOICE_TOOLS_OPENAI_KEY "not-needed"
echo 'VOICE_TOOLS_OPENAI_KEY=not-needed' >> "$HERMES_HOME/.env"
```

### Edge TTS fallback (no API key needed)
If the openai provider can't connect (missing env var), switch to Edge TTS:
```yaml
tts:
  provider: edge
  edge:
    voice: zh-CN-XiaoxiaoNeural
```
Edge TTS is cloud-based, ~1.8s per request vs Kokoro's ~0.2s after warm-up, but requires zero setup.

## Windows Startup Folder

`%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\`

Place `.vbs` files here for silent autostart. The unified `Nova-AI.vbs` launches both ComfyUI and Kokoro on boot.
