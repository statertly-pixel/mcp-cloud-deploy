---
name: nova-ai-image-generation
description: "Generate images using Nova (ComfyUI local SDXL server). Call via execute_code or terminal. Server runs at http://127.0.0.1:8188 with SDXL model."
version: 1.0.0
author: Vivica
tags: [comfyui, nova, sdxl, image-generation, txt2img]
category: creative
---

# Nova AI - Local Image Generation

Nova is a local ComfyUI instance running on port 8188 with SDXL base model.

## Architecture

```
┌──────────────────────────────┐
│ Nova Server (ComfyUI 0.27.0) │  ← localhost:8188
│  ├── SDXL 1.0 (6.9GB model) │
│  ├── RTX 4060 8GB VRAM      │
│  └── Embedded Python 3.13    │
└──────────┬───────────────────┘
           │ REST API
┌──────────▼───────────────────┐
│ Hermes Agent (Vivica)        │
│  → nova_generate.py          │
│  → execute_code / terminal   │
└──────────────────────────────┘
```

## Quick Generate

### From execute_code:
```python
from hermes_tools import terminal

result = terminal(
    'python3 /c/Users/state/ComfyUI/nova_generate.py '
    '--prompt "your prompt here" '
    '--width 1024 --height 1024 --steps 25 --seed -1 '
    '--output /c/Users/state/ComfyUI/outputs/output.png',
    timeout=300
)
```

### Parameters
| Flag | Default | Description |
|------|---------|-------------|
| `--prompt` / `-p` | (required) | Positive prompt |
| `--negative` / `-n` | "worst quality..." | Negative prompt |
| `--seed` / `-s` | -1 (random) | Random seed |
| `--width` / `-W` | 1024 | Image width |
| `--height` / `-H` | 1024 | Image height |
| `--steps` / `-t` | 25 | Sampling steps (20-30 for SDXL) |
| `--cfg` / `-c` | 7.0 | CFG scale (4-9 for SDXL) |
| `--output` / `-o` | stdout | Output file path |
| `--list-models` | - | List available checkpoints |

## Server Lifecycle

### Start Nova
```bat
C:\Users\state\ComfyUI\start_nova.bat
```
Or via VBS (background, no window):
```bat
wscript C:\Users\state\ComfyUI\start_nova.vbs
```

### Auto-start on boot
`Nova-AI.vbs` is in the Windows startup folder (`%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\`). It probes port 8188 before launching to prevent duplicate instances.

### Check if running
```bash
curl http://127.0.0.1:8188/system_stats
```

### Stop Nova
Kill the python process via Task Manager or:
```bash
curl -X POST http://127.0.0.1:8188/interrupt
```

### Free VRAM after generation
```bash
curl -s -X POST http://127.0.0.1:8188/free \
  -H "Content-Type: application/json" \
  -d '{"unload_models": true, "free_memory": true}'
```

> For Windows-specific deployment details (VBS launch, model download workarounds, path quoting), see `references/windows-deployment.md`.

## Models Location
`C:\Users\state\ComfyUI\ComfyUI_windows_portable\ComfyUI\models\checkpoints\`

Current model: `sd_xl_base_1.0.safetensors` (6.9GB)

## Tips for Good Results
- SDXL works best at 1024x1024 or similar (not 512x512)
- Steps 20-30 for balanced quality/speed
- CFG 6-8 for natural results
- Add "architectural" or specific style keywords for design work
- For architectural elevations: use canny ControlNode for geometry preservation
