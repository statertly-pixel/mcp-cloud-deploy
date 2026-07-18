# Multi-Service Bootstrapper Reference

## Bootstrapper VBS Template

Place at `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Hermes-Bootstrapper.vbs`.

```vbs
' Hermes-Bootstrapper.vbs — Unified Hermes Agent Lifecycle Manager
Option Explicit
Dim WshShell, Http, Fso
Set WshShell = CreateObject("WScript.Shell")
Set Http = CreateObject("MSXML2.ServerXMLHTTP.6.0")
Set Fso = CreateObject("Scripting.FileSystemObject")

Dim LOG_FILE, PRIORITY_SCRIPT
LOG_FILE = "C:\Users\state\.hermes-bootstrapper.log"
PRIORITY_SCRIPT = "C:\Users\state\.hermes\scripts\Set-HermesPriority.ps1"

Sub Log(msg)
    Dim ts, file
    ts = Now()
    On Error Resume Next
    Set file = Fso.OpenTextFile(LOG_FILE, 8, True)
    file.WriteLine "[" & ts & "] " & msg
    file.Close
    On Error GoTo 0
End Sub

Function IsHealthy(url, timeoutMs)
    On Error Resume Next
    Http.open "GET", url, False
    Http.setTimeouts 2000, 2000, 2000, timeoutMs
    Http.send ""
    If Err.Number = 0 And Http.Status >= 200 And Http.Status < 500 Then
        IsHealthy = True
    Else
        IsHealthy = False
    End If
    On Error GoTo 0
End Function

Function WaitForService(url, desc, maxWaitSec)
    Dim waited, ok
    waited = 0: ok = False
    Log "  Waiting for " & desc & " (max " & maxWaitSec & "s)..."
    Do While waited < maxWaitSec
        If IsHealthy(url, 3000) Then
            Log "  [OK] " & desc & " ready (" & waited & "s)"
            ok = True: Exit Do
        End If
        WScript.Sleep 2000: waited = waited + 2
    Loop
    If Not ok Then Log "  [WARN] " & desc & " timed out"
    WaitForService = ok
End Function

' === Boot Sequence ===
Log "=== Boot Start ==="

' 1) FlClash proxy
On Error Resume Next
WshShell.RegWrite "HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings\ProxyEnable", 0, "REG_DWORD"
WScript.Sleep 1000
WshShell.Run """C:\Program Files\FlClash\FlClash.exe""", 7, False
On Error GoTo 0
Log "FlClash launched"

' 2) Hermes Gateway
WScript.Sleep 3000
WshShell.Run "hermes gateway run --replace", 0, False
Log "Gateway started"
WScript.Sleep 5000

' 3) Nova AI (ComfyUI)
If Not IsHealthy("http://127.0.0.1:8188/system_stats", 3000) Then
    WshShell.Run "cmd /c ""C:\Users\state\ComfyUI\start_nova.bat""", 0, False
    Call WaitForService("http://127.0.0.1:8188/system_stats", "Nova AI", 60)
Else
    Log "Nova AI already running"
End If

' 4) Kokoro TTS
WScript.Sleep 2000
If Not IsHealthy("http://127.0.0.1:8880/v1/audio/voices", 3000) Then
    WshShell.Run "cmd /c ""C:\Users\state\Kokoro-FastAPI\start_kokoro.bat""", 0, False
    Call WaitForService("http://127.0.0.1:8880/v1/audio/voices", "Kokoro TTS", 45)
Else
    Log "Kokoro TTS already running"
End If

' 5) Knowledge Bridge
If Not IsHealthy("http://127.0.0.1:8080/", 3000) Then
    Dim KB_CMD
    KB_CMD = "cmd /c start /B python3 C:\Users\state\knowledge-server\server.py"
    WshShell.Run KB_CMD, 0, False
    Call WaitForService("http://127.0.0.1:8080/", "Knowledge Bridge", 15)
Else
    Log "Knowledge Bridge already running"
End If

' 6) Apply priorities
WScript.Sleep 3000
WshShell.Run "powershell.exe -WindowStyle Hidden -ExecutionPolicy Bypass -File """ & PRIORITY_SCRIPT & """ -Apply", 0, True
Log "Priorities applied"

Log "=== Boot Complete ==="
```

## Priority Manager PS1 Template

Place at `%USERPROFILE%\.hermes\scripts\Set-HermesPriority.ps1`.

Core structure:

```powershell
param([switch]$Apply, [switch]$Status)

# Collect processes
$AllPython = Get-WmiObject Win32_Process | Where-Object {
    $_.Name -like 'python*' -or $_.Name -eq 'Hermes.exe'
}

# Group by role
$Groups = @{}
$Groups['Gateway'] = $AllPython | Where-Object { $_.CommandLine -like '*hermes_cli*serve*' }
$Groups['NovaAI']  = $AllPython | Where-Object { $_.CommandLine -like '*ComfyUI*main*' }
$Groups['Kokoro']  = $AllPython | Where-Object { $_.CommandLine -like '*uvicorn*8880*' }

# Priority mapping
$Prios = @{
    'Gateway' = [System.Diagnostics.ProcessPriorityClass]::AboveNormal
    'NovaAI'  = [System.Diagnostics.ProcessPriorityClass]::BelowNormal
    'Kokoro'  = [System.Diagnostics.ProcessPriorityClass]::BelowNormal
}

# Apply: iterate each group, set priority via Get-Process
if ($Apply) {
    foreach ($g in $Groups.Keys) {
        foreach ($p in $Groups[$g]) {
            $proc = Get-Process -Id $p.ProcessId -ErrorAction SilentlyContinue
            if ($proc) { $proc.PriorityClass = $Prios[$g] }
        }
    }
}
```

See `Set-HermesPriority.ps1` in the user's `.hermes/scripts/` directory for the full implementation with status reporting, memory monitoring, and desktop/GUI priority handling.

## AGENTS.md Template

Place at `%USERPROFILE%\.hermes\AGENTS.md`:

```markdown
# Hermes Agent — Bound Service Management

This agent manages the following background services:

| Service | Port | Priority | Start cmd |
|---------|------|----------|-----------|
| Nova AI (ComfyUI) | 8188 | BelowNormal | `cd ComfyUI && python_embeded/python.exe -u ComfyUI/main.py --listen 0.0.0.0 --port 8188` |
| Kokoro TTS | 8880 | BelowNormal | `cd Kokoro-FastAPI && uv run uvicorn api.src.main:app --host 0.0.0.0 --port 8880` |
| Knowledge Bridge | 8080 | BelowNormal | `cd knowledge-server && python3 server.py` |

**Never** `taskkill /f /im python.exe` — kills all services. Use `taskkill /f /pid <PID>`.
Bootstrapper log: `%USERPROFILE%\.hermes-bootstrapper.log`
Priority manager: `%USERPROFILE%\.hermes\scripts\Set-HermesPriority.ps1`
```
