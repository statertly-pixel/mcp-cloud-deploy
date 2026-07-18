# Windows ComfyUI Deployment Reference

Covers Windows-specific deployment quirks discovered during local deployment.

## Quick Comparison: comfy-cli vs Portable

| Factor | comfy-cli | Portable (.7z) |
|--------|-----------|----------------|
| Requires Git | ✅ Yes (GitPython) | ❌ No |
| Requires terminal bash | ✅ Yes (comfy launch) | ❌ VBS background works |
| Python environment | System Python | Embedded Python 3.13 + CUDA |
| Model management | `comfy model download` | Manual download |
| Custom nodes | `comfy node install` | Manual git clone or extract |
| Best for | Linux/headless | Windows without Git Bash |

## VBS Background Launch Pattern (No Terminal Needed)

When the terminal tool can't run (Git Bash missing) or you need a silent autostart:

**Step 1: Create `start_nova.bat`**
```bat
@echo off
set GIT_PYTHON_GIT_EXECUTABLE=C:\Program Files\Git\mingw64\bin\git.exe
cd /d "C:\Users\state\ComfyUI\ComfyUI_windows_portable"

:: Check if already running
curl -s http://127.0.0.1:8188/system_stats >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo Already running, exiting...
    exit /b 0
)

.\python_embeded\python.exe -u .\ComfyUI\main.py --listen 0.0.0.0 --port 8188
```

**Step 2: Create `start_nova.vbs`**
```vb
Set WshShell = CreateObject("WScript.Shell")
Set Http = CreateObject("MSXML2.ServerXMLHTTP.6.0")

On Error Resume Next
Http.open "GET", "http://127.0.0.1:8188/system_stats", False
Http.send ""
If Err.Number = 0 And Http.Status = 200 Then
    ' Already running - do nothing
Else
    WshShell.Run "cmd /c ""C:\path\to\start_nova.bat""", 0, False
End If
On Error Goto 0
```

**Step 3: Add to startup folder**
Place `start_nova.vbs` in `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\`

## Recovery After Process Kill

### Problem: ComfyUI won't start — "Port 8188 is already in use" or "database is locked"
After a forced kill (`taskkill /f /im python.exe`), stale processes may hold the port or database lock.

### Check port
```bash
netstat -ano | grep :8188
```

### Kill by PID
```bash
taskkill /f /pid <PID>
```

### Delete stale database lock
```bash
rm -f "C:\Users\state\ComfyUI\ComfyUI_windows_portable\ComfyUI\user\comfyui.db.lock"
```

### Clean restart
```bash
rm -f comfyui.db.lock && ./python_embeded/python.exe -u ./ComfyUI/main.py --listen 0.0.0.0 --port 8188
```

### Process isolation warning
**Never** use `taskkill /f /im python.exe` — it kills ALL Python processes (Nova + Kokoro + other tools).
Use targeted kills: find PID with `netstat -ano | grep :PORT` then `taskkill /f /pid <PID>`.

## Downloading Models via curl (When comfy-cli Unavailable)

Large models time out MCP tools (300s limit). Workaround:

```cmd
:: SDXL 1.0 (6.9GB) - needs long timeout
curl -L -o "models\checkpoints\sd_xl_base_1.0.safetensors" _
  "https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/_
   resolve/main/sd_xl_base_1.0.safetensors"
```

If MCP timeout kills the download, use `start /B` in a separate cmd window.

## Checking if Nova is Running

```bash
curl -s http://127.0.0.1:8188/system_stats | python3 -c "
import sys,json
d=json.load(sys.stdin)
print(f'ComfyUI {d[\"system\"][\"comfyui_version\"]}')
print(f'GPU: {d[\"devices\"][0][\"name\"]}')
print(f'VRAM: {d[\"devices\"][0][\"vram_free\"]/1024**3:.1f}GB free')
"
```

## Freeing VRAM After Generation

```bash
curl -s -X POST http://127.0.0.1:8188/free \
  -H "Content-Type: application/json" \
  -d '{"unload_models": true, "free_memory": true}'
```
