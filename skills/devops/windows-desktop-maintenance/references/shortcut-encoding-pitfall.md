# Shortcut Scanning on CJK/Emoji Windows Desktops

Reproduction of the encoding pitfall encountered during desktop cleanup on a Chinese Windows system with emoji-prefixed folder names.

## The Problem

Desktop folders named with emoji prefixes (e.g. `📁_应用快捷方式`, `📁_图片`) are **not addressable** via PowerShell COM objects when invoked through git-bash's terminal. The UTF-8 encoded emoji characters get garbled by the terminal encoding layer before reaching `WScript.Shell.CreateShortcut()`.

### Symptom

```powershell
# Path has emoji: C:\Users\state\Desktop\📁_应用快捷方式\Hermes.lnk
$s = $shell.CreateShortcut($_.FullName)
# → Error: "无法绑定参数，因为参数 Path 为空字符串"
# (Cannot bind argument because parameter Path is empty string)
```

The emoji `📁` (`U+1F4C1`) is a 4-byte UTF-8 sequence (`F0 9F 93 81`). When piped through git-bash, it may be:
- Truncated to a single `F0` (leading byte without continuation bytes)
- Converted to `??` (lossy ASCII fallback)
- Split across buffer boundaries

Either way, the resulting path is invalid, and `CreateShortcut` receives an empty-string-or-garbage argument.

## Verified Workaround

**Copy lnk files to a temp directory with a plain-ASCII path before checking them.**

```powershell
$tmp = [System.IO.Path]::GetTempPath() + "lnk_check"
New-Item -ItemType Directory -Force -Path $tmp | Out-Null

# Copy all shortcuts from emoji-pathed folders to the ASCII temp dir
Get-ChildItem "$env:USERPROFILE\Desktop" -Filter "*.lnk" -Recurse | ForEach-Object {
    Copy-Item $_.FullName "$tmp\$($_.Name)" -Force
}

# Now check from the ASCII path — CreateShortcut works perfectly
$shell = New-Object -ComObject WScript.Shell
Get-ChildItem "$tmp\*.lnk" | ForEach-Object {
    $s = $shell.CreateShortcut($_.FullName)
    $target = $s.TargetPath
    if (Test-Path $target) { "OK   $($_.Name)" } else { "BROKEN $($_.Name)" }
}

Remove-Item $tmp -Recurse -Force
```

## Why the Workaround Works

`WScript.Shell.CreateShortcut()` internally calls the Windows Shell API (`IShellLink`), which operates on the raw Unicode path string. When the path is a simple ASCII path (`C:\Users\...\Temp\lnk_check\Hermes.lnk`), there's no encoding layer to corrupt it, and the COM call succeeds. The original emoji paths only fail because the shell/terminal layer garbles them before they reach the API.

## UTF-8 BOM in Script Files

When writing `.ps1` scripts with `write_file` (the Hermes tool), the files are saved as clean UTF-8 without BOM. But if a user edits them in Notepad, Notepad adds a UTF-8 BOM (`EF BB BF`). The BOM is harmless for PowerShell (`powershell.exe` handles it), but causes `sed` and other Unix tools to see an invisible prefix character.

## Alternative: Python Binary Parsing

For environments where PowerShell COM is unavailable or unreliable, fall back to Python binary parsing:

```python
with open('shortcut.lnk', 'rb') as f:
    data = f.read()

# Shell Link magic bytes
if data[4:20] == b'\x01\x14\x02\x00\x00\x00\x00\x00\xc0\x00\x00\x00\x00\x00\x00F':
    # Extract target path from the link info structure
    text = data.decode('utf-16-le', errors='replace')
    for line in text.split('\x00'):
        line = line.strip()
        if len(line) > 5 and (line[1:3] == ':\\' or line.startswith('\\\\')):
            target = line
            exists = os.path.exists(target)
            break
```

This is more fragile than COM (the Shell Link binary format has optional structures), but works in pure Python with no encoding dependency.
