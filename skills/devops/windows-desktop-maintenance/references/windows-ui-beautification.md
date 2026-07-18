# Windows UI Beautification — Tool Comparison

Research date: 2026-07-02
Baseline requirement: TranslucentTB (taskbar transparency), evaluate additional tools on memory/performance trade-off.

## Evaluated Tools

### TranslucentTB (Baseline)

| Attribute | Value |
|-----------|-------|
| **Memory** | ~3-8 MB RAM |
| **CPU** | Near zero (idle) |
| **Price** | Free (GPLv3 open source) |
| **Install** | Microsoft Store, winget, or GitHub Releases |
| **Source** | https://github.com/TranslucentTB/TranslucentTB |
| **Stars** | 19.8k |
| **Active** | Yes — last commit 4 months ago (2026-03) |
| **Win11** | Full support (24H2+) |

**Features:**
- Taskbar states: Normal, Opaque, Clear, Blur, Acrylic
- Dynamic modes per window state (visible, maximized, start opened, search, task view)
- Color picker with alpha / live preview
- Hide/show Aero Peek button (Win10) / taskbar line (Win11)
- Compatible with RoundedTB and ExplorerPatcher

**Verdict**: Baseline. Install first, zero trade-off.

### RoundedTB

| Attribute | Value |
|-----------|-------|
| **Memory** | ~5-15 MB |
| **Price** | Free (open source) |
| **Install** | Microsoft Store or GitHub Releases |
| **Source** | https://github.com/RoundedTB/RoundedTB |

**Features:**
- Round taskbar corners
- Add margins around taskbar
- Segment taskbar (separate start area from system tray)
- Works alongside TranslucentTB

**Availability note (2026-07):** RoundedTB was NOT found on winget (`winget search RoundedTB` returned empty). The Microsoft Store listing (product ID 9MT4QVZJQZ3J) may work if the store is available, but GitHub Releases is the most reliable source. If GitHub API is unreachable (China VPN issue), try again later or use direct browser download.

**Verdict**: Add if the user wants rounded corners. Fully compatible.

### Windhawk

| Attribute | Value |
|-----------|-------|
| **Memory** | ~5-10 MB (core) + module overhead |
| **Price** | Free (open source) |
| **Install** | https://windhawk.net |
| **Source** | https://github.com/ramensoftware/windhawk |

**Features:**
- Modular modding platform for Windows UI
- Modules: taskbar transparency, start menu, file explorer, context menus
- No system file modification -- sandboxed
- Each module can be enabled/disabled independently

**Verdict**: Lightweight alternative if user wants more than just taskbar changes. Safer than ExplorerPatcher.

### StartAllBack

| Attribute | Value |
|-----------|-------|
| **Memory** | ~20-40 MB |
| **Price** | ~$5 (paid) |
| **Install** | https://www.startallback.com |

**Features:**
- Complete Windows 11 UI restoration (taskbar, start menu, file explorer)
- Taskbar: never combine, labels, small icons, full context menus
- Start menu: Win7/Win10 style
- Explorer: ribbon, command bar, details pane

**Verdict**: Use only if the user wants to fundamentally change Win11 UX to Win10 style. Paid. Higher memory than TB + RoundedTB combined.

### ExplorerPatcher

| Attribute | Value |
|-----------|-------|
| **Memory** | ~30-50 MB |
| **Price** | Free (open source) |
| **Source** | https://github.com/valinet/ExplorerPatcher |

**Features:**
- Restore Windows 10 taskbar behavior on Windows 11
- Disable Win11 context menu
- Customize tray icons

**Verdict**: Higher memory, modifies system files (can cause Update instability). Prefer Windhawk or StartAllBack.

### TaskbarXI

| Attribute | Value |
|-----------|-------|
| **Memory** | ~8-15 MB |
| **Price** | Free |

**Features:**
- Auto-hide taskbar
- Expand on hover

**Verdict**: Too narrow. TranslucentTB already covers basic taskbar changes.

## Recommendation Combo

### Lightweight (Recommended)

- TranslucentTB (taskbar transparent/acrylic) -> ~5 MB
- RoundedTB (rounded corners) -> ~10 MB
- Total: **~15 MB**
- Effect: Clean, modern taskbar without sacrificing performance

### Moderate (Add Windhawk modules)

- TranslucentTB + RoundedTB + Windhawk
- Add only needed modules (taskbar, context menu)
- Total: **~20-25 MB**

### Heavy (Complete overhaul)

- StartAllBack -> ~30 MB
- Or StartAllBack + Wallpaper Engine (if user already has it)
- Total: **~30-270 MB**

## Comparison Matrix

| Tool | RAM | Price | System mods | Win11 | Compatible with TB |
|------|-----|-------|-------------|-------|-------------------|
| TranslucentTB | ~5 MB | Free | None | Yes | -- |
| RoundedTB | ~10 MB | Free | None | Yes | Yes |
| Windhawk | ~10 MB | Free | Sandboxed | Yes | Yes |
| StartAllBack | ~30 MB | $5 | Registry | Yes | Partial |
| ExplorerPatcher | ~40 MB | Free | System files | Yes | Yes |
| TaskbarXI | ~12 MB | Free | None | Yes | Yes |
| Wallpaper Engine | ~218 MB | $4 | None | Yes | Yes |

## Installation Methods

### TranslucentTB -- winget (fastest, CLI-only)
```powershell
winget install CharlesMilette.TranslucentTB --accept-package-agreements
```
**Note**: Installs the Microsoft Store version. No store account needed. Available after install but won't auto-start until configured.

### TranslucentTB -- Microsoft Store (GUI)
```powershell
start ms-windows-store://pdp/?productid=9PF4KZ2VN4W9
```

### TranslucentTB -- Portable (GitHub, no store needed)
```powershell
# Download latest portable zip from GitHub releases
# Extract to a stable location like C:\Tools\TranslucentTB
# Create shortcut in shell:startup for autostart
```

### RoundedTB -- Microsoft Store
```powershell
start ms-windows-store://pdp/?productid=9MT4QVZJQZ3J
```

### Post-Install: Launch TranslucentTB
After winget installation, `shell:AppsFolder` launch may fail from git-bash context. Fix:
```powershell
# Find AUMID and launch
$app = Get-StartApps | Where-Object { $_.Name -like '*Translucent*' }
Start-Process "shell:AppsFolder$($app.AppId)"
```
Or simply reboot -- the app appears in Start Menu after restart. Right-click tray icon > "Open at boot" for autostart.

### Enable Autostart (Portable)
```powershell
$wshell = New-Object -ComObject WScript.Shell
$shortcut = $wshell.CreateShortcut("$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Startup\TranslucentTB.lnk")
$shortcut.TargetPath = "C:\Tools\TranslucentTB\TranslucentTB.exe"
$shortcut.Save()
```
