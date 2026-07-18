# Windows ADB Path Resolution Pitfall

## The Problem

`adb.exe` is a **native Windows executable**. When launched from git-bash (MSYS2/MinGW), POSIX-style paths like `/c/Users/state/kelivo_export/MANIFEST.json` are **NOT** automatically translated to Windows paths by the subprocess layer. This means:

```
# ❌ Fails — git-bash path not recognized by adb.exe
/c/Users/state/AppData/.../adb.exe push /c/Users/state/kelivo_export/MANIFEST.json /sdcard/

# ❌ Also fails — escaping doesn't help
/c/Users/state/AppData/.../adb.exe push "C:\Users\state\kelivo_export\MANIFEST.json" /sdcard/
```

The error message is opaque:
```
adb: error: cannot stat 'C:\Users\state\kelivo_export\MANIFEST.json': No such file or directory
```

## Root Cause

The path `/c/Users/state/kelivo_export` from git-bash's perspective resolves in the MSYS2 layer to `C:\c\Users\state\kelivo_export` on the Windows side. This is because MSYS2 prepends `/c` as a virtual mount point for the `C:` drive. When Python (running under git-bash) checks `os.path.isdir('/c/Users/state/kelivo_export')`, it returns `True` through the MSYS2 translation layer. But when adb.exe receives `C:\c\Users\state\kelivo_export\MANIFEST.json`, that path doesn't exist in the Windows filesystem (there's no `C:\c\` directory).

## The Fix: Use `os.path.realpath()` from Python

```python
import os, subprocess

EXPORT = "/c/Users/state/kelivo_export"              # git-bash path (works for Python)
real_path = os.path.realpath(EXPORT)                 # → "C:\\c\\Users\\state\\kelivo_export"
local_file = os.path.join(real_path, "MANIFEST.json") # → "C:\\c\\Users\\state\\kelivo_export\\MANIFEST.json"

ADB = r"C:\Users\state\AppData\Local\..."            # Use native Windows path
r = subprocess.run([ADB, "push", local_file, "/sdcard/kelivo/"])
# Now it works because real_path IS a real Windows path that adb.exe understands
```

## Why `terminal()` Can't Push Directly

The `terminal()` tool runs inside git-bash. If you try:
```bash
ADB="/c/Users/state/.../platform-tools/adb.exe"
"$ADB" push /c/Users/state/kelivo_export/MANIFEST.json /sdcard/kelivo/
```

- The shell sees `/c/Users/state/kelivo_export/MANIFEST.json` and tries to stat it
- Git-bash translates it to `C:\c\Users\state\kelivo_export\MANIFEST.json` for the native `adb.exe`
- `C:\c\` doesn't exist → error

## Correct Approach (use `python3 -c` or `execute_code`)

Always use Python's `subprocess.run()` with `os.path.realpath()`:

```python
import subprocess, os

ADB = r"C:\Users\state\AppData\Local\Microsoft\WinGet\Packages\Google.PlatformTools_Microsoft.Winget.Source_8wekyb3d8bbwe\platform-tools\adb.exe"
EXPORT_DIR = "/c/Users/state/kelivo_export"

real_dir = os.path.realpath(EXPORT_DIR)

# Push one file
subprocess.run([ADB, "push", os.path.join(real_dir, "MANIFEST.json"), "/sdcard/kelivo/"])

# Push a whole directory
subprocess.run([ADB, "push", os.path.join(real_dir, "skills"), "/sdcard/kelivo/"])
```

## Alternative: Create Files in a Direct Windows Path

If you create the export directory using a native Windows path from the start, the issue doesn't arise:
```python
# Using os.path.join with Windows-native roots avoids MSYS2 translation entirely
export = os.path.join("C:\\", "Users", "state", "kelivo_export")
# This is already a Windows path — no realpath() needed
```

But if the `execute_code` sandbox can't see that path (different filesystem namespace), you're stuck. The reliable pattern is to create via `execute_code`, then push from `terminal()` using Python subprocess with `realpath()`.
