---
name: windows-desktop-maintenance
description: "Scan, clean, and organize Windows desktops and user directories — find broken shortcuts, empty folders, junk/temp files, and QR code artifacts; handle emoji/unicode path encoding issues on Chinese/Japanese Windows systems."
version: 1.0.0
author: agent
platforms: [windows]
created_by: agent
category: devops
---

# Windows Desktop Maintenance

Clean up and organize Windows desktops and user directories. Covers detecting broken .lnk shortcuts, empty folders, temp file blowout, stale migration/install scripts, QR code artifacts, and encoding pitfalls with non-ASCII paths (emoji, CJK characters).

## Scanning Strategy

Use a **two-tool approach** — Python for file system enumeration (reliable Unicode handling) and PowerShell only for COM-reliant operations (shortcut target resolution, WMI).

### Why Not Just One Tool

| Tool | Strengths | Weaknesses |
|------|-----------|------------|
| **Python** | Full Unicode support, walks directories reliably, reads binary files | Cannot resolve .lnk targets (Windows Shell Link format is complex) |
| **PowerShell** | COM `WScript.Shell.CreateShortcut` resolves .lnk targets | Unicode/emoji script paths fail when piped through git-bash terminal |
| **Bash/git-bash** | Quick for simple operations | Unicode corruption on CJK/emoji paths, blocklisted commands |

### Recommended Pipeline

```
bash ──▶ Python scan.py ──▶ PowerShell check_shortcuts.ps1 ──▶ bash cleanup
```

1. **Python** — scan filesystem for: empty folders, file sizes, file types, QR codes, installers, test artifacts
2. **PowerShell** — resolve .lnk targets using `WScript.Shell` COM object; copy lnk files to a plain-ASCII temp dir first to avoid emoji/CJK path encoding corruption
3. **bash** — `rm`/`rmdir` for deletion, `mv` for reorganization

## Broken Shortcut Detection

### PowerShell (reliable with ASCII paths)

```powershell
$shell = New-Object -ComObject WScript.Shell
Get-ChildItem "C:\Some\Path\*.lnk" | ForEach-Object {
    try {
        $s = $shell.CreateShortcut($_.FullName)
        $target = $s.TargetPath
        if (Test-Path $target) { Write-Host "OK   $($_.Name)" }
        else { Write-Host "BROKEN $($_.Name) -> $target" }
    } catch { Write-Host "BROKEN $($_.Name)" }
}
```

### Working Around Unicode/Emoji Path Encoding Issues

When desktop folder names contain emoji (e.g. `📁_脚本`) or CJK characters:

**Problem**: PowerShell COM object (`WScript.Shell.CreateShortcut`) chokes on paths with non-ASCII characters when invoked via git-bash's terminal. Symptoms: `CreateShortcut("C:\Users\...\📁_应用快捷方式\Hermes.lnk")` throws "Cannot bind argument" with empty string error.

**Fix**: Copy .lnk files to a plain-ASCII temp directory first, then check them:

```powershell
$src = [Environment]::GetFolderPath('Desktop')
$tmp = [System.IO.Path]::GetTempPath() + "lnk_check"
New-Item -ItemType Directory -Force -Path $tmp | Out-Null

Get-ChildItem $src -Filter "*.lnk" -Recurse | ForEach-Object {
    Copy-Item $_.FullName "$tmp\$($_.Name)" -Force
}

# Now check from the ASCII-path temp dir
$shell = New-Object -ComObject WScript.Shell
Get-ChildItem "$tmp\*.lnk" | ForEach-Object { ... }

Remove-Item $tmp -Recurse -Force
```

### Quick Check via File Size

As a fallback when COM is unavailable: valid `.lnk` files are typically 800-3000 bytes. Files under 300 bytes are almost certainly broken.

## .url Files (Web Shortcuts)

These are plaintext INI-style files. Read the target directly:

```bash
grep "URL=" shortcut.url
# → URL=steam://rungameid/394360
```

Common valid URL schemes: `steam://`, `http://`, `https://`, `file://`.

## Empty Folder Detection

```python
import os
for dirpath, dirnames, filenames in os.walk(root_dir):
    if not filenames and not dirnames:
        print(f"EMPTY {dirpath}")
```

Or PowerShell:
```powershell
Get-ChildItem $dir -Directory | Where-Object {
    (Get-ChildItem $_.FullName -Recurse -File -Force).Count -eq 0
}
```

Note: `-Recurse -File -Force` means "deep scan including hidden files". A folder with only hidden `.` entries but no real files is truly empty.

## Junk File Categories

When scanning, classify files into:

| Category | Examples | Action |
|----------|----------|--------|
| **Migration/install scripts** | `.ps1`, `.bat`, `.sh` from an old setup | Delete if setup is complete |
| **Test artifacts** | `test-*.pptx`, `test-*.js`, `test-*.py` | Delete |
| **QR codes** | `*qrcode*.png`, `*qr*.png`, `*login*.png` | Delete (one-time auth) |
| **Screenshots** | `*screenshot*.png`, edge-*.png | Review/delete |
| **Old installers** | Duplicate `.exe`/`.msi`/`.zip` installers | Keep newest, delete older |
| **Zero-byte orphans** | `NUL`, `UTF8`, empty files | Delete |
| **Config dumps** | `display-dump.json`, `*.json` from config tools | Delete if config is stable |
| **Temp** | `%TEMP%` contents | Clear if > 500 MB (system-managed, no individual file tracking) |

## Desktop Reorganization Pattern

Follow the user's existing naming convention — on Chinese Windows systems, folders are commonly prefixed with `📁_`:

```
📁_脚本     (Python/batch scripts)
📁_图片     (Images, screenshots)
📁_文档     (Documents, text files)
📁_安装包   (Installers)
📁_学习资料  (Study materials)
📁_应用快捷方式 (Application shortcuts)
📁_游戏快捷方式 (Game shortcuts)
```

Move files with `mv` and maintain the existing convention:

```bash
mkdir -p "/c/Users/state/Desktop/📁_脚本"
mv "/c/Users/state/Desktop/analyze_image.py" "/c/Users/state/Desktop/📁_脚本/"
```

## Startup Bug Hunting

When a user reports error popups or unexplained behavior at boot, systematically check:

### 1. Scan the Startup Folder

```powershell
# List all startup items from the Start Menu folder
Get-ChildItem "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Startup"

# And from the All Users startup folder
Get-ChildItem "$env:ProgramData\Microsoft\Windows\Start Menu\Programs\Startup"
```

**What to look for:**
- **Backup/stale files**: `.backup`, `.bak`, `.utf8bak` variants of real scripts that will error when Windows tries to run them
- **Orphaned temp paths**: entries pointing to `%TEMP%` paths that no longer exist
- **Broken shortcuts**: `.lnk` files whose targets were uninstalled (use `WScript.Shell.CreateShortcut` to check)
- **Duplicate entries**: the same script appearing multiple times under different names

### 2. Scan Registry Run Keys

```powershell
# Current user
Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"

# Local machine (all users)  
Get-ItemProperty "HKLM:\Software\Microsoft\Windows\CurrentVersion\Run"

# RunOnce (runs once then deletes itself)
Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\RunOnce"
Get-ItemProperty "HKLM:\Software\Microsoft\Windows\CurrentVersion\RunOnce"
```

**What to look for:**
- Paths containing `%TEMP%` — temp files are often cleaned, leaving dead entries
- Paths that no longer exist — use `Test-Path` on the command segment
- Multiple entries launching the same program (resource waste)

### 3. Read Windows Event Log for Boot Errors

```powershell
# System errors in the last 24 hours (Level 1=Critical, 2=Error)
Get-WinEvent -FilterHashtable @{
    LogName='System'; Level=1,2
    StartTime=(Get-Date).AddHours(-24)
} -MaxEvents 30 | Select-Object TimeCreated, Id, LevelDisplayName, ProviderName, Message
```

**Common patterns to identify:**
- **Failed Windows Updates** — `Microsoft-Windows-WindowsUpdateClient` errors with `0x800...` codes. Check if the update is for an uninstalled app (safe to ignore) or a driver/security update (needs fixing)
- **Driver failures** — Wi-Fi/Bluetooth adapters failing power transitions
- **Service start failures** — automatic services that fail to start (check if the service binary exists)

### 4. Check Scheduled Tasks That Run at Boot

```powershell
Get-ScheduledTask | Where-Object {$_.State -eq 'Ready'} |
    Select-Object TaskName, TaskPath, State
```

Cross-reference suspicious task names against their actions:
```powershell
Get-ScheduledTask -TaskName "SomethingSuspicious" | Get-ScheduledTaskInfo
schtasks /query /tn "SomethingSuspicious" /v /fo list
```

### 5. Check Automatic Services That Failed to Start

```powershell
Get-Service | Where-Object {
    $_.StartType -eq 'Automatic' -and $_.Status -ne 'Running'
} | Select-Object Name, DisplayName, Status
```

Most update services (`edgeupdate`, `GoogleUpdater*`, etc.) being stopped is normal — they only run when checking for updates. Services like `MapsBroker` being stopped is also normal.

### 6. Fix Pattern

For each issue found:
1. **Backup/stale startup scripts** → delete the backup variants, keep the real one
2. **Orphaned temp paths** → delete the registry Run entry (if present) or ignore if already cleaned
3. **Failed updates for uninstalled apps** → hide the update via Windows Update troubleshooter, or verify the app was intentionally removed
4. **Port conflict on services** → add port-probing health check before launch (see nova-ai-image-generation skill for VBS launch pattern)
5. **Add missing autostart** → if the user needs a service at boot (e.g. Nova AI), place a `.vbs` or `.lnk` in the startup folder

### 7. Boot Error Prevention via Registry

When popups recur at every boot and the root cause can't be fully fixed (e.g. no admin rights to disable a service), suppress the dialogs via registry:

#### Suppress All Crash Dialogs (HKCU)

```powershell
$basePath = "HKCU:\Software\Microsoft\Windows\Windows Error Reporting"
Set-ItemProperty -Path $basePath -Name "Disabled" -Value 1 -Type DWord
Set-ItemProperty -Path $basePath -Name "LoggingDisabled" -Value 1 -Type DWord
Set-ItemProperty -Path $basePath -Name "ErrorMode" -Value 2 -Type DWord
```

- `ErrorMode=2` suppresses all WerFault.exe crash dialogs
- `Disabled=1` suppresses WER "check for solution" dialogs
- These are HKCU so no admin required; persist across reboots

#### Disable Edge Game Assistant (HKCU Policy)

When Edge Update triggers OnLogonLaunchError because the game-assist installer is missing:

```powershell
$edgePolicy = "HKCU:\Software\Policies\Microsoft\Edge"
if (!(Test-Path $edgePolicy)) { New-Item -Path $edgePolicy -Force | Out-Null }
Set-ItemProperty -Path $edgePolicy -Name "GameAssistantEnabled" -Value 0 -Type DWord
Set-ItemProperty -Path $edgePolicy -Name "UpdateDefault" -Value 0 -Type DWord
```

- `GameAssistantEnabled=0` prevents Edge from trying to install the missing game-assist package
- `UpdateDefault=0` prevents Edge from triggering the update service on logon
- HKCU policy takes precedence over HKLM for the current user

#### When to Use Prevention vs Fix

| Scenario | Approach |
|----------|----------|
| Can identify and fix root cause | Fix the root cause (preferred) |
| Root cause needs admin rights | Use registry suppression |
| Third-party bug with no fix available | Suppress dialog + note in event log |
| Recurring but non-critical | Suppress and monitor |

### 8. VBScript Boot Script Encoding Pitfall

**Symptom**: Startup `.vbs` scripts pop up error dialogs at boot:
- `800A0408` — "无效字符" (Invalid character) at line 1, col 1
- `800A0409` — "未结束的字符串常量" (Unterminated string constant) at various lines

**Root Cause**: VBScript (`cscript.exe`/`wscript.exe`) only reads ANSI encoding (GBK on Chinese systems, Windows-1252 on Western). It does NOT support:

| Encoding | Problem | Error |
|----------|---------|-------|
| **UTF-8 with BOM** (EF BB BF) | BOM byte sequence interpreted as garbage chars | 800A0408 at (1,1) |
| **UTF-8 without BOM** | Multi-byte Unicode chars (`—`, `═`, `✅`, `⚠`, Chinese) misinterpreted as broken ANSI; one byte may form an accidental `"` (0x22) breaking string parsing | 800A0409 at various lines |

**Detection** — check first 3 bytes of the file:
```powershell
$bytes = [System.IO.File]::ReadAllBytes("path\to\script.vbs")
if ($bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) {
    Write-Host "Has UTF-8 BOM - will fail!"
}
```

**Fix** — two-step process:

Step 1: Replace all non-ASCII characters with ASCII equivalents:
- `—` (em dash, U+2014) → `-`
- `═` (box drawing, U+2550) → `=`
- `⚠` (warning, U+26A0) → `[WARN]` or `!`
- `✅` (check mark, U+2705) → `[OK]` or `[x]`
- `→` (arrow, U+2192) → `->`
- Chinese/CJK characters in comments → English equivalents or remove

Step 2: Re-save as ANSI (GBK on Chinese systems):
```powershell
$f = "path\to\script.vbs"
$content = [System.IO.File]::ReadAllText($f)
$ansi = [System.Text.Encoding]::GetEncoding(936)  # GBK for Chinese Windows
$ansiBytes = $ansi.GetBytes($content)
[System.IO.File]::WriteAllBytes($f, $ansiBytes)
```

For code page 1252 (Western Windows), use `[System.Text.Encoding]::GetEncoding(1252)`.

**Verification** — run cscript briefly; if it times out instead of erroring, the fix worked:
```powershell
& cscript.exe "//nologo" "path\to\script.vbs"
# Timeout (infinite loop/normal) = OK
# Immediate error = still broken
```

### 9. Clean Up After Deployment

After installing large software (like ComfyUI):
- Delete the downloaded archive from `%TEMP%` (can be 2GB+)
- Clear stale `.lock` files if the service is running fine
- Verify no duplicate processes were spawned by repeated startup attempts

## .url Shortcut Validation

`.url` files are plaintext INI — no COM needed. Grep the target directly:

```bash
grep "URL=" "/c/path/to/shortcut.url"
# → URL=steam://rungameid/394360
```

Valid schemes: `steam://`, `http://`, `https://`, `file://`. An empty URL or a file:// target pointing to a missing path counts as broken.

## Verification After Cleanup

Always verify deletions with a secondary scan. Use the comprehensive Python scanner bundled with this skill:

```bash
python <skill_dir>/scripts/comprehensive-scan.py
```

This scans Desktop, Downloads, workspace, and Temp in one pass, classifying files by type and flagging loose files, empty dirs, old installers, and migration artifacts.

Always verify deletions with a secondary scan:

```bash
# Verify desktop is clean
ls -la "/c/Users/$USER/Desktop/"
echo "---"
# Check the cleaned areas specifically
ls -1 "/c/Users/$USER/Desktop/📁_文档/" "/c/Users/$USER/Desktop/📁_脚本/" 2>/dev/null
```

Also verify leftover files are legitimate content, not leftover junk:
- `package.json` / `node_modules/` → npm project deps, keep
- `*.md` with meaningful names → documentation, keep
- `.git/` → version control, keep
- Symlinks/junctions → verify they point to real locations

### Known Boot Error Fixes

#### MicrosoftEdgeUpdate.exe OnLogonLaunchError (0x80070002)

**Symptom**: Edge Update tries to run a "game-assist-package" or "post-upgrade" installer on logon, but the installer path doesn't exist. Triggers WER dialog.

**Cause**: Edge Update registry references an `Installer\setup.exe` path under `Application\<version>\` that was cleaned up during a previous update. The pending install state persists.

**Fix**:
```powershell
# 1. Kill any running Edge Update processes
Stop-Process -Name MicrosoftEdgeUpdate -Force -ErrorAction SilentlyContinue

# 2. Clear the pending install directory
Remove-Item "C:\Program Files (x86)\Microsoft\EdgeUpdate\Install\*" -Force -ErrorAction SilentlyContinue

# 3. Disable game-assist auto-install via registry
Set-ItemProperty -Path "HKLM:\Software\Microsoft\EdgeUpdate\Clients\{56EB18F8-B008-4CBD-B6D2-8C97FE7E9062}" -Name "on-logon-game-assist-update" -Value 0 -Type DWord -ErrorAction SilentlyContinue
```

#### ArmouryCrate.UserSessionHelper.exe Crash (0xc0000005)

**Symptom**: ASUS Armoury Crate User Session Helper crashes on logon with access violation in ntdll.dll. Known bug in Armoury Crate 6.5.4.0 on Windows 11 Insider builds.

**Impact**: Non-critical — the main Armoury Crate Service continues running. The crash is cosmetic.

**Fix**: Update Armoury Crate via ASUS Armoury Crate app, or disable the UserSessionHelper service component if not needed. No registry fix available — requires ASUS patch.

#### .NET Runtime 4.0 API Initialization Error (HRESULT: 0x80004005)

**Symptom**: Recurring .NET Runtime error at boot: "Failed to initialize the API connection or structure."

**Impact**: Usually a Windows Installer or Background Intelligent Transfer Service issue. Non-critical if the services eventually start.

**Fix**:
```powershell
# Reset Windows Installer
msiexec /unregister
msiexec /regserver

# Reset BITS
Reset-BitsTransfer -AllBits
```

## System Optimization Workflow

When the user asks to clean up C drive, free space, or optimize boot performance, follow this systematic pipeline:

### Phase 1: Diagnose Space and Memory

```powershell
# C drive space
Get-PSDrive C | Format-List Used,Free

# Top memory consumers (non-essential candidates)
Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 20 Name, @{N='MB';E={[math]::Round($_.WorkingSet64/1MB,1)}}, Description | Format-Table -AutoSize
```

### Phase 2: Clean C Drive Junk

Delete in this order, each is safe:

```bash
# 1. Windows Temp files (safe to delete all)
rm -rf /c/Windows/Temp/*

# 2. User Temp files  
rm -rf /c/Users/*/AppData/Local/Temp/*

# 3. Prefetch (Windows will rebuild on next boot)
rm -f /c/Windows/Prefetch/*

# 4. Windows Update cache (safe — will redownload if needed)
rm -rf "/c/Windows/SoftwareDistribution/Download/"*

# 5. Recycle Bin
rm -rf "/c/\$Recycle.Bin/"*

# 6. .NET assembly cache
rm -rf "/c/Windows/assembly/NativeImages_v4.0.30319/"*/
```

**Typical yield**: 10-20 GB freed on a system that hasn't been cleaned in months.

### Phase 3: Disable Non-Essential Background Services

Identify services/processes that the user doesn't need, then stop + disable:

| Process | Memory | Typical Use Case | Disable If |
|---------|--------|------------------|------------|
| `PhoneExperienceHost` | ~235 MB | Phone Link (phone-screen mirroring) | Not using phone sync |
| `wallpaper32` (Wallpaper Engine) | ~218 MB | Dynamic wallpapers | User preference — ask first |
| `OneDrive` | ~192 MB | Cloud sync | Using alternative sync or manual |
| `NVIDIA Overlay` | ~242 MB | In-game overlay | Not gaming / use lightweight overlay |
| `AdskAccessCore` | ~197 MB | Autodesk license service | No Autodesk products installed |
| `McAfee WebAdvisor` | ~50 MB | Browser security | User has anti-virus already |
| `OfficePLUS Service` | ~30 MB | Office add-in | Not using Office PLUS features |
| `StartMenuExperienceHost` | ~217 MB | Windows Start menu | **Do NOT disable** — core Windows component |
| `TextInputHost` | ~213 MB | Touch keyboard/voice | **Do NOT disable** — core Windows component |

**Disable via registry (no admin needed for HKCU):**
```powershell
# Remove from auto-start
Remove-ItemProperty -Path "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run" -Name "ServiceName" -ErrorAction SilentlyContinue
```

**Disable via services (requires admin):**
```powershell
Set-Service -Name "PhoneExperienceHost" -StartupType Disabled -ErrorAction SilentlyContinue
```

**Total potential savings**: 700 MB+ from non-essential services.

**Disable via registry (no admin needed for HKCU):**
```powershell
# Remove from auto-start
Remove-ItemProperty -Path "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run" -Name "ServiceName" -ErrorAction SilentlyContinue
```

### Phase 4: Boot Error Prevention

See "Boot Error Prevention via Registry" section above for crash dialog suppression.

## Windows UI Beautification

When the user asks for Windows UI beautification, the reference document at `references/windows-ui-beautification.md` contains tool comparisons, measured memory footprints, and recommendations. The baseline is always **TranslucentTB** (~5-8 MB, open source, Microsoft Store) for taskbar transparency.

## Pitfalls

- **PowerShell + emoji paths**: The `WScript.Shell` COM object corrupts paths with `📁` or CJK characters when invoked via git-bash. Always copy lnk files to an ASCII-only temp directory first.
- **`before-quit` handler**: If cleaning up the Hermes Desktop config, note that `app.on('before-quit')` in Electron is NOT awaited — any async work started there must be fire-and-forget.
- **Desktop.ini**: Windows creates this automatically in every folder. Never delete it — it stores folder customization settings.
- **.lnk vs .url**: `.lnk` files are binary Shell Link format; `.url` files are plaintext INI. Only `.lnk` needs COM for target resolution.
- **PowerShell via git-bash**: Multi-line PowerShell heredocs often break due to git-bash's quoting. Write temp `.ps1` files with `write_file` (which creates proper UTF-8), then execute with `powershell.exe -NoProfile -ExecutionPolicy Bypass -File path\\to\\script.ps1`.
- **Do NOT delete `desktop.ini`**: It's auto-created by Windows Explorer and stores folder customization (icon layout, background, sorting). Deleting it causes the folder to reset to defaults, which looks like a bug to the user.
- **VBScript string concat with `"""` is fragile**: In VBScript, `"""` inside a string literal produces one `"`. But when concatenating a variable that already contains quotes, the total quote count can easily double up. Example — `" -File """ & PRIORITY_SCRIPT """ -Apply"` where `PRIORITY_SCRIPT = "\"C:\\path\\script.ps1\""` produces ` -File ""C:\path\script.ps1"" -Apply` (double outer quotes). Fix: inline the path as a literal string `"C:\\path\\script.ps1"` and use `" -File """ & "C:\\path\\script.ps1" & """ -Apply"` for single quotes. Test by running `cscript.exe //nologo script.vbs` — a timeout means it's running correctly (no compile error); an immediate error means the string is malformed.
- **Shared workspace content**: A global-workspace directory may contain `node_modules/`, `.git/`, `package.json` — these are real project dependencies. Distinguish between migration/one-off scripts (safe to delete) and project infrastructure (keep).
