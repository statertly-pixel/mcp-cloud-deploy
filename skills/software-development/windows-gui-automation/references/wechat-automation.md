# WeChat (微信) Automation on Windows

Sending messages via the WeChat desktop client using raw MCP computer-control tools.

## App Info

- Process name: `Weixin.exe`
- Window title: `微信`
- Child/mini-program processes: `WeChatAppEx.exe` (multiple instances)
- Minimizes to system tray — clicking taskbar icon toggles restore/minimize
- Window position/size may **change** after minimize → restore. Always re-check `list_all_windows`.

## Bringing WeChat to Foreground

`focus_window("微信")` typically fails with `"句柄无效"` (invalid handle).

### Preferred: Click on visible portion + verify

If WeChat is behind other windows but not minimized:

1. `list_all_windows()` — find the WeChat window position + size
2. Click on its title bar or right-side edge (e.g. `x = 1047 + 1344 - 100`, `y = 242 + 20`)
3. `get_active_window()` — confirm title is now `微信`
4. Proceed with interaction

### Alternative: PowerShell Win32 API (preserves state)

Write a `.ps1` script to `ShowWindow` + `BringWindowToTop`:

```powershell
# Step 1: Find the visible WeChat process
Get-Process -Name Weixin | Where-Object MainWindowTitle -eq "微信"

# Step 2: Get its main window handle
(Get-Process -Id <PID>).MainWindowHandle

# Step 3: Bring it forward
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
if ([Win32]::IsIconic($h)) { [Win32]::ShowWindow($h, 9) }
Start-Sleep -Milliseconds 300
[Win32]::BringWindowToTop($h)
```

`SetForegroundWindow` may return `False` due to Windows security — `ShowWindow` + `BringWindowToTop` is more reliable even if the window doesn't become *active* foreground.

### Nuclear: Kill and relaunch

```
run_command("taskkill /F /IM Weixin.exe")
wait(2)
launch_app(path="...Weixin.exe")  # find path from Get-Process
wait(5-8)
```

⚠️ Loses notifications, ongoing calls. Only as last resort.

## Finding a Contact

### Using the chat-list search bar

The search bar is at the top of the chat-list column (middle panel of WeChat).

**Coordinates vary** — always fresh-verify with `screenshot()` + `vision_analyze`.
At 2560×1600 with a restored window at (1047, 242):
- Search bar ≈ (1305, 325)
- Bounding box ≈ x: 1170–1440, y: 310–340

**Workflow:**

1. Bring WeChat to foreground
2. Click on the search bar (from vision_analyze coordinates)
3. `type_text("contact name")` — e.g. `郭一迪`
4. Wait ~1s, `screenshot()`, `vision_analyze()` to verify search executed and contact appeared
5. Click on the matching contact in the results

**Note:** The search bar is internal to WeChat, NOT the Windows taskbar search. Partial name matching works (typing `郭一` will find `郭一迪`).

## Sending a Message

After the contact's chat is open:

1. Click on the chat input area (bottom-right of WeChat window)
2. Either `type_text(text)` for short messages, or
   `clipboard_set(text)` → `press_key("ctrl+v")` for long formatted content
3. Press `Enter` to send

For long formatted messages, clipboard paste is more reliable than `type_text`.

## Verified Approximate Coordinates (2560×1600)

*These are session-specific. Always verify with screenshot + vision_analyze.*

| Element | Approx X | Approx Y |
|---------|----------|----------|
| Search bar | ~1305 | ~325 |
| Contacts icon (left sidebar) | ~1105 | ~490 |
| Contact list items | ~1300 | 410–1190 |
| Chat input area | varies | varies |

## Key Pitfalls

- **Restored window position differs from pre-minimize.** After clicking the taskbar icon to restore a minimized WeChat, `list_all_windows` will show a new position. Do NOT reuse coordinates from before minimize.
- **`type_text` types into nowhere if WeChat isn't active.** After `BringWindowToTop`, verify with `get_active_window()` before typing.
- **WeChat has multiple `Weixin.exe` and `WeChatAppEx.exe` processes.** The one with `MainWindowTitle -eq "微信"` is the main UI window.
- **Search may not register on first click.** If `type_text` doesn't produce visible input, click the search bar again at slightly different coordinates and retry.
- **`clipboard_set` works without window focus** — you can prepare the clipboard content before bringing WeChat to front, then just paste.
