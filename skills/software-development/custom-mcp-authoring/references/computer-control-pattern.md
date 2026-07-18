# Computer Control MCP Server Pattern

A concrete example of a custom MCP server for Windows desktop automation — mouse, keyboard, screen capture, and application launch.

## Stack

- **Python 3.14** (`python3` — system interpreter, not Hermes venv)
- **pyautogui 0.9.54** — mouse/keyboard automation
- **mss 10.2.0** — fast screen capture
- **keyboard 0.13.5** — low-level keyboard control
- **pynput 1.8.2** — input device monitoring
- **pygetwindow 0.0.9** — window management
- **FastMCP 1.28** — MCP server framework

## Install

```bash
python3 -m pip install pyautogui mss keyboard pynput pygetwindow mcp
```

## Tool Categories (25 tools)

### Mouse
| Tool | Parameters | Description |
|------|-----------|-------------|
| `get_cursor_position` | — | Current (x, y) |
| `mouse_move` | x, y, duration=0.5 | Move to (x, y) |
| `mouse_click` | x?, y?, button=left, clicks=1, interval=0.1 | Click at position |
| `mouse_double_click` | x?, y?, button=left | Double-click |
| `mouse_right_click` | x?, y? | Right-click |
| `mouse_drag` | start_x, start_y, end_x, end_y, duration=0.5 | Drag from-to |
| `scroll` | clicks, x?, y? | Scroll (positive=up) |

### Keyboard
| Tool | Parameters | Description |
|------|-----------|-------------|
| `type_text` | text, interval=0.05 | Type Unicode text |
| `press_key` | key | Press+release (supports "ctrl+c") |
| `hotkey` | *keys | Simultaneous combo |
| `key_down` / `key_up` | key | Hold/release |

### Screen
| Tool | Parameters | Description |
|------|-----------|-------------|
| `screenshot` | filename? | Full screen to PNG |
| `screenshot_region` | left, top, width, height, filename? | Region capture |
| `get_screen_size` | — | Width x height |
| `get_pixel_color` | x, y | RGB + hex |
| `locate_on_screen` | image_path, confidence=0.8 | Image search |

### Application
| Tool | Parameters | Description |
|------|-----------|-------------|
| `launch_app` | app_path, args?, wait=2.0 | Launch executable |
| `open_url` | url, browser=msedge | Open in browser |
| `get_window_position` | window_title_substring | Find window rect |
| `focus_window` | window_title_substring | Bring to front |

### Utility
| Tool | Parameters | Description |
|------|-----------|-------------|
| `run_command` | command, timeout=30 | Shell command |
| `wait` | seconds=1.0 | Sleep |
| `list_screenshots` | — | List captured PNGs |
| `get_platform_info` | — | OS + screen info |

## Screenshot-and-Vision Feedback Loop

The key technique for GUI automation when you can't see the screen directly:

```
1. Take screenshot       → mss / pyautogui.screenshot()
2. Save to known path    → ~/AppData/Local/hermes/mcp-screenshots/
3. Inspect with          → vision_analyze(image_url=path, question="...")
4. Get coordinates       → vision_analyze returns element positions
5. Execute action        → mouse_click(x, y) / type_text(text)
6. Verify with screenshot → repeat from step 1
```

### Coordinate Mapping

When analyzing a region screenshot, remember to add the region offset:

```python
# Screenshot taken at region (left=800, top=750, width=960, height=200)
# Vision analysis says element is at image coords (x=680, y=120)
# Screen coords are: screen_x = 800 + 680 = 1480, screen_y = 750 + 120 = 870
```

### Clipboard Pasting for Non-ASCII

`pyautogui.write()` may not handle Chinese/Unicode characters reliably in some environments. Use the clipboard method instead:

```python
import pyperclip, pyautogui, time
text = "你好世界"
pyperclip.copy(text)
time.sleep(0.3)
pyautogui.hotkey('ctrl', 'v')
```

## Registration

```bash
# Register (test connection first)
hermes mcp add computer-control \
  --command python3 \
  --args "C:\Users\state\AppData\Local\hermes\mcp-servers\computer-control.py"

# Tools appear as mcp_computer_control_* after session restart
```

## Paths

- **Server script**: `~/AppData/Local/hermes/mcp-servers/computer-control.py`
- **Screenshot dir**: `~/AppData/Local/hermes/mcp-screenshots/`
- **Hermes config**: `~/AppData/Local/hermes/config.yaml` (mcp_servers section)
- **Edge**: `/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe`

## Known Issues

- pyautogui.FAILSAFE=True: moving mouse to top-left corner aborts the script
- Chinese text in pyautogui.write() may produce garbled output on some Windows setups — prefer clipboard paste
- `mss.mss()` is deprecated in v10+, use `mss.MSS()` instead
- `sct.output()` was removed in mss v10 — use `sct.shot(monitor=<dict>, output=<path>)`
