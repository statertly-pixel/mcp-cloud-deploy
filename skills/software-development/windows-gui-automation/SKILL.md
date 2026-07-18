---
name: windows-gui-automation
description: |-
  Automate Windows desktop applications using raw MCP computer-control
  tools (screenshot, OCR, mouse, keyboard, window management). For
  when the high-level `computer_use` vocabulary is unavailable or the
  task requires direct pixel-level manipulation of native Windows apps.
version: 1.0.0
platforms: [windows]
metadata:
  hermes:
    tags: [windows, gui, automation, desktop, mcp-tools]
    category: software-development
    related_skills: [computer-use]
---

# Windows GUI Automation (Raw MCP Tools)

Use this skill when you need to drive Windows desktop applications
(WeChat, QQ, native installer UIs, Photoshop dialogs, or any app that
must be automated through pixel+input manipulation) using the raw
`mcp__computer_control__*` tool set.

The high-level `computer_use` action vocabulary is preferred when
available. Reach for these raw tools when:

- The `computer_use` tool is not installed or configured
- You need EasyOCR for CJK text (not available in `computer_use`)
- The task demands pixel-level precision (color matching, region cropping)
- Killing and restarting a tray-based app is the only way to bring it forward

## Required Tools

The following `mcp__computer_control__*` tools are assumed available:

| Category | Tools |
|----------|-------|
| Screenshot | `screenshot` |
| Vision | `vision_analyze` (pair with screenshot) |
| OCR | `screen_ocr` (Tesseract), `screen_ocr_easy` (EasyOCR) |
| Text find | `screen_find_text` |
| Color find | `screen_find_color` (unstable — prefer vision_analyze) |
| Mouse | `mouse_click`, `mouse_double_click`, `mouse_move`, `mouse_drag` |
| Keyboard | `type_text`, `press_key`, `hotkey` |
| Window | `list_all_windows`, `focus_window`, `get_window_position`, `launch_app`, `get_active_window`, `minimize_window` |
| System | `run_command`, `get_screen_size` |
| Clipboard | `clipboard_get`, `clipboard_set` |

## The Canonical Loop

Most automation tasks follow this iteration:

```
1. screenshot()
2. vision_analyze(screenshot, question about target UI)
3. mouse_click(x, y) or type_text(text)
   — interact based on coordinates from step 2
4. screenshot() — verify result
5. If needed, goto 2
```

This is inherently more fragile than the `computer_use` tool's
element-index based automation. Every interaction requires visual
verification in the next step.

## Chinese Text Recognition

When the interface has any Chinese (CJK) text:

| Method | Tool | Quality | Notes |
|--------|------|---------|-------|
| Tesseract | `screen_ocr(lang="chi_sim+eng")` | Poor | Fast but frequently garbage for CJK |
| **EasyOCR** | **`screen_ocr_easy(region=...)`** | **Good** | Slow first load (~10-20s for model download), then fast |

> **Always prefer EasyOCR** for Chinese text. Tesseract produces
> unreadable output on Chinese interfaces.

## Window Management for Tray-Based Apps

Many Windows apps (WeChat, QQ, Discord, Steam) minimize to the
**system tray / notification area** rather than closing.

### Detection

- `focus_window(title)` fails with `"句柄无效"` (invalid handle)
- `list_all_windows` shows `is_minimized: true` + position `(-32000, -32000)`

### Kill-and-relaunch pattern (nuclear — loses state)

```
1. run_command("taskkill /F /IM <process_name>")
2. wait(2)
3. launch_app(path="<full exe path>")
4. wait(5-8) — app needs time to initialize
5. screenshot() — verify it appeared
```

⚠️ Kills unread notifications, ongoing calls, unsaved state. Use only as last resort.

### PowerShell window-focus alternative (preferred — preserves state)

When `focus_window` fails with invalid handle, use PowerShell to restore
and bring the window forward without killing it:

```powershell
# 1. Find the WeChat process with a visible "微信" title
#    Run this in run_command to get the PID:
Get-Process -Name Weixin | Where-Object MainWindowTitle -eq "微信"

# 2. Get its main window handle:
(Get-Process -Id <PID>).MainWindowHandle

# 3. Write and run a PowerShell script that calls Win32 APIs:
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Win32 {
    [DllImport("user32.dll")]
    public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")]
    public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll")]
    public static extern bool IsIconic(IntPtr hWnd);
    [DllImport("user32.dll")]
    public static extern bool BringWindowToTop(IntPtr hWnd);
}
"@
$h = [IntPtr]<handle_value>
if ([Win32]::IsIconic($h)) { [Win32]::ShowWindow($h, 9) }  # SW_RESTORE
Start-Sleep -Milliseconds 300
[Win32]::BringWindowToTop($h)
```

**Important:** `SetForegroundWindow` may return `False` due to Windows
security restrictions (a process cannot steal foreground from another).
`ShowWindow` + `BringWindowToTop` is more reliable — the window will
appear even if it doesn't become the *active* foreground window. After
calling this, use `get_active_window` and `list_all_windows` to verify.

### Clicking on a visible portion of the target window

If the window is not minimized but covered by other windows, click on
any visible edge (title bar extension, right edge peeking out). Then
verify with `get_active_window`:

```
1. list_all_windows() — find target window position + size
2. Click on its title bar area at (window.x + window.width - 100, window.y + 20)
   — aim for a right-side portion not covered by stacking windows
3. get_active_window() — confirm "title" is now the target
4. screenshot() — visual confirmation
```

### Clicking taskbar icons (unreliable)

Pixel coordinates for taskbar icons vary by:
- Screen resolution
- Number of pinned/running apps
- Taskbar alignment (centered on Win11 ≠ left on Win10)
- System tray width

If you must click a taskbar icon:
- Use `locate_on_screen(image_path)` with a cropped icon template if available
- Or screenshot the taskbar + vision_analyze asking for exact coordinates
- Taskbar Y ≈ `screen_height - 48` on Windows 11
- System tray ≈ rightmost 200px

## Key Shortcuts

| Action | Key | Notes |
|--------|-----|-------|
| App switcher | `alt+tab` | Unreliable with >3 windows |
| Show desktop | `win+d` | Good starting point |
| Open Run | `win+r` | |
| Search | `win+s` | |

## Pitfalls

- **`screenshot_region` may error** with positional-arg bugs. Fall back to full `screenshot()` + scoped `vision_analyze` question.
- **`screen_find_color` can crash** with integer overflow on tolerance. Use `vision_analyze` on a screenshot instead.
- **Vision analysis** occasionally fails ("Connection error"). Retry once before changing strategy.
- **Alt+Tab cycles** unpredictably. With >3 windows, use `win+d` first, then click taskbar.
- **WeChat auto-login**: After kill+relaunch, WeChat may auto-login if session token is still valid (usually a few hours). If a QR code appears, session expired — cannot proceed without phone scan.
- **Killing an app loses** unread notifications, ongoing calls, or unsaved state. Use only as last resort.
- **Window position changes after minimize/restore.** Always re-check `list_all_windows` after changing a window's state — the restored position/size may differ from the original.
- **`get_active_window` is the reliable focus check.** After clicking on a window, call `get_active_window` to confirm it received focus — don't assume from coordinates alone.
- **`type_text` requires the target window to be active.** If text types into nowhere, the window likely lost focus. Re-focus and retry.
- **WeChat has multiple process types.** `Weixin.exe` is the main app; `WeChatAppEx.exe` are child/mini-program processes. Target `Weixin` for window management.
- **Search bar coordinates shift with window state.** On restore from minimized, WeChat may render at a different position. Use `vision_analyze` on a fresh screenshot to locate elements each time.

## Reference Files

Check `references/` for session-specific automation recipes:

- `references/wechat-automation.md` — WeChat desktop client automation (find contact, send message)
