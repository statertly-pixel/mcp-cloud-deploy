---
name: comfyui-windows-portable
description: "Deploy ComfyUI Portable on Windows for headless/agent use — download, extract (7-Zip), launch with embedded Python, download models without comfy-cli, and wire up agent-access via REST API. Covers the gap when comfy-cli is unavailable (no git, restricted permissions)."
version: 1.0.0
author: Vivica
tags: [comfyui, windows, portable, headless, deployment, agent-setup]
category: creative
---

# ComfyUI Windows Portable (Agent Deployment)

Deploy ComfyUI on Windows using the **Portable** release when comfy-cli
is unavailable (no git installed, restricted permissions, or you want a
self-contained install with embedded Python + CUDA).

This is a companion to the main `comfyui` skill. The Portable path is
a standalone fallback — no pip, no git, no venv pollution needed.

## When to Use This Path

- The agent's `terminal` tool requires git-bash but `bash.exe` is missing
- `comfy` CLI install fails with `ImportError: Failed to initialize: Bad git executable`
- You need a self-contained ComfyUI that doesn't touch system Python
- Target machine has NVIDIA GPU but restricted software installation rights
- You want the fastest path from zero to running server on Windows

## Architecture

```
ComfyUI_windows_portable/
├── ComfyUI/
│   ├── main.py              # Server entry point
│   ├── models/
│   │   └── checkpoints/     # Put .safetensors here
│   ├── custom_nodes/
│   └── user/
├── python_embeded/          # Python 3.13 + PyTorch + CUDA (standalone, ~2 GB)
│   └── python.exe
├── run_nvidia_gpu.bat       # Interactive launch
├── run_cpu.bat
└── update/
```

The embedded Python is completely independent from system Python and the
Hermes venv. It comes with PyTorch + CUDA pre-installed.

## Step-by-Step Deployment

### 1. Hardware Check

Run this before downloading:

```bat
:: Check GPU (need NVIDIA with ≥6 GB VRAM)
nvidia-smi
:: Or via wmic:
wmic path win32_VideoController get name,adapterram
```

| VRAM | Capable Models |
|------|----------------|
| ≥6 GB | SD 1.5 |
| ≥8 GB | SDXL |
| ≥12 GB | Flux Dev, SD3 |
| ≥16 GB | Flux Dev + ControlNet, video |

### 2. Download the Portable Archive

From GitHub releases:
```bat
curl -L -o "%TEMP%\comfyui_portable.7z" ^
  "https://github.com/comfyanonymous/ComfyUI/releases/latest/download/ComfyUI_windows_portable_nvidia.7z"
```

The file is ~2 GB compressed (7z format), ~4.2 GB extracted.

**Note:** curl may follow a redirect chain; the saved file might get a `.zip`
extension despite being a 7z archive. 7-Zip autodetects the format regardless.

### 3. Extract with 7-Zip

Check if 7-Zip is available:
```bat
where 7z || dir "C:\Program Files\7-Zip\7z.exe"
```

If missing, install it:
```bat
winget install 7zip.7zip
```

Extract:
```bat
"C:\Program Files\7-Zip\7z.exe" x "%TEMP%\comfyui_portable.7z" -o"C:\Users\%USERNAME%\ComfyUI" -y
```

### 4. Download a Model

No comfy-cli needed — download directly with curl.

**SDXL** (~6.5 GB, best for 8 GB VRAM):
```bat
curl -L -o "C:\Users\%USERNAME%\ComfyUI\ComfyUI_windows_portable\ComfyUI\models\checkpoints\sd_xl_base_1.0.safetensors" ^
  "https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/resolve/main/sd_xl_base_1.0.safetensors"
```

**SD 1.5** (~4 GB, for 6 GB VRAM):
```bat
curl -L -o "models\checkpoints\v1-5-pruned-emaonly.safetensors" ^
  "https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5/resolve/main/v1-5-pruned-emaonly.safetensors"
```

**Flux Dev fp8** (~12 GB, for 16+ GB VRAM):
```bat
curl -L -o "models\checkpoints\flux1-dev-fp8.safetensors" ^
  "https://huggingface.co/Comfy-Org/flux1-dev/resolve/main/flux1-dev-fp8.safetensors"
```

### 5. Launch the Server (Headless)

Create a batch file (`start_comfyui.bat`):
```bat
@echo off
cd /d "C:\Users\%USERNAME%\ComfyUI\ComfyUI_windows_portable"
.\python_embeded\python.exe -u .\ComfyUI\main.py ^
  --listen 0.0.0.0 ^
  --port 8188 ^
  --output-directory "C:\Users\%USERNAME%\ComfyUI\outputs" ^
  > "C:\Users\%USERNAME%\ComfyUI\comfyui.log" 2>&1
```

Key flags:
- `--listen 0.0.0.0` — bind to all interfaces (omit for localhost only)
- `--port 8188` — change if port is taken
- `--output-directory` — where images are saved
- `-u` — unbuffered stdout/stderr, needed for log capture

To launch from an agent (cmd):
```bat
start /B "" "C:\Users\%USERNAME%\ComfyUI\ComfyUI_windows_portable\python_embeded\python.exe" -u "C:\Users\%USERNAME%\ComfyUI\ComfyUI_windows_portable\ComfyUI\main.py" --listen 0.0.0.0 --port 8188
```

Or via PowerShell (fully detached):
```powershell
Start-Process -NoNewWindow -FilePath "python_embeded\python.exe" ^
  -ArgumentList "-u", "ComfyUI\main.py", "--listen", "0.0.0.0", "--port", "8188" ^
  -RedirectStandardOutput "comfyui.log" -RedirectStandardError "comfyui.err"
```

### 6. Verify It's Running

```bat
curl http://127.0.0.1:8188/system_stats
```
Expected response includes `"device": {"devices": [{"name": "NVIDIA ..."}]}`.

If it doesn't respond, check the log file for errors (missing model, port
conflict, CUDA init failure).

## Accessing the API

Once running, the REST API works identically to a comfy-cli installation:

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/system_stats` | GET | Health check, device info |
| `/api/prompt` | POST | Submit workflow for execution |
| `/api/upload/image` | POST | Upload image for img2img/inpaint |
| `/api/view` | GET | Download generated image |
| `/queue` | GET | View queue |
| `/interrupt` | POST | Cancel running job |
| `/free` | POST | Free GPU memory |

The skill scripts (`run_workflow.py`, `check_deps.py`, etc.) from the main
`comfyui` skill work against this server — just point them at
`http://127.0.0.1:8188`.

## MCP Shell Quoting (Important for Agents)

When running Windows commands from an MCP `computer_control_run_command` or
similar tool, beware of cmd.exe quoting:

**Do** — write commands as a batch file first, then execute it:
```bat
:: write start_nova.bat, then:
cmd /c C:\path\to\start_nova.bat
```

**Don't** — inline complex commands with nested quotes:
```bat
:: This fails: quotes get mangled by MCP shell parser
cmd /c ""C:\Program Files\7-Zip\7z.exe" x "%TEMP%\file.7z" -o"C:\path" -y"
```

Solution: write batch files with `write_file` → execute them.

## Pitfalls

1. **Git not installed:** comfy-cli (`uv tool install comfy-cli`) installs fine
   but crashes on first run because Python's `git` library can't find `git.exe`.
   The Portable path bypasses this entirely.

2. **SDXL download timeout:** At ~6.5 GB on consumer connections, the download
   can exceed 300s MCP timeout. Use a longer timeout, background the curl, or
   download a smaller model first for testing.

3. **Cannot open as zip archive:** The GitHub release file is actually 7z
   despite sometimes being served with a `.zip` filename. 7-Zip handles this
   correctly; other extractors may not.

4. **Port conflicts:** If port 8188 is already in use, change with `--port`.
   Check with: `netstat -ano | findstr 8188`

5. **Embedded Python is slow to start:** First import of `torch` with CUDA
   initialization can take 10-30 seconds. This is normal — just wait.
