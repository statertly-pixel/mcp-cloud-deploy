---
name: android-phone-management
description: Manage Android phones via ADB over USB — query package info, install/uninstall APKs, pull/analyze APKs, launch intents, check device status, set up companion apps (GadgetBridge, Termius, etc.)
---

# Android Phone Management via ADB

## Overview
Manage a connected Android phone over USB ADB. Covers querying device/app info, installing software, analyzing APKs, and launching intents. Designed for ongoing phone-as-agent workflows (MCP embedding, companion watch apps).

## Prerequisites
- ADB installed (`Google.PlatformTools` via winget at `~/AppData/Local/Microsoft/WinGet/Packages/.../platform-tools/adb.exe`)
- Phone connected via USB with USB debugging enabled
- ADB authorized (accept RSA key on phone)

## Key Paths
```bash
ADB="C:/Users/$USER/AppData/Local/Microsoft/WinGet/Packages/Google.PlatformTools_Microsoft.Winget.Source_8wekyb3d8bbwe/platform-tools/adb.exe"
```

## Common Operations

### 1. Check Phone Connection
```bash
"$ADB" devices -l
```
Output format: `<serial>  device product:<model> model:<model> device:<codename>`

### 2. Get Phone Info
```bash
"$ADB" shell getprop ro.product.manufacturer  # OnePlus, Huawei, etc.
"$ADB" shell getprop ro.build.version.release  # Android version e.g. 16
```

### 3. Query Package Info
```bash
# List all installed packages
"$ADB" shell pm list packages -f

# Filter by app name
"$ADB" shell pm list packages -f | findstr -i "kelivo gadget termius"

# Detailed package dump
"$ADB" shell dumpsys package com.example.app
# Key fields: versionName, versionCode, firstInstallTime, lastUpdateTime,
#             targetSdk, minSdk, permissions, providers, activities

# Get permissions
"$ADB" shell pm list permissions -g -d com.example.app

# Get APK path
"$ADB" shell pm path com.example.app
# Returns: package:/data/app/~~hash/com.example.app-hash==/base.apk
```

### 4. Install / Uninstall APKs
```bash
# Install
"$ADB" install "C:/path/to/app.apk"
# Success output: "Performing Streamed Install\nSuccess"

# Uninstall
"$ADB" uninstall com.example.app
```

### 5. Pull APK for Analysis
```bash
# Get path first, then pull
"$ADB" shell pm path com.example.app
"$ADB" pull /data/app/~~hash/com.example.app-hash==/base.apk C:/Users/state/app.apk
```

### 6. Analyze APK Structure (Python)
```python
import zipfile
apk = r'C:\Users\state\app.apk'
with zipfile.ZipFile(apk, 'r') as z:
    names = z.namelist()
    # Check for Flutter
    flutter = [n for n in names if 'flutter' in n.lower()]
    # Get DEX files
    dex = [n for n in names if n.endswith('.dex')]
    # Get icons/logos
    icons = [n for n in names if 'icon' in n.lower() or 'logo' in n.lower()]
    # Get assets
    assets = [n for n in names if n.startswith('assets/flutter_assets/assets/')]
    # Check for MCP, service, plugin related
    mcp = [n for n in names if 'mcp' in n.lower()]
    # Get JSON configs
    configs = [n for n in names if n.endswith('.json')]
```

### 7. Launch Intents (Play Store, URLs, etc.)
```bash
# Open Google Play Store to a specific app
"$ADB" shell am start -a android.intent.action.VIEW \
    -d "market://details?id=com.example.app"

# Open URL in browser
"$ADB" shell am start -a android.intent.action.VIEW \
    -d "https://play.google.com/store/apps/details?id=com.example.app"
```

### 7b. Send Commands to Foreground Termux via Input
When `am broadcast` to Termux's `RunCommandService` fails (common on Chinese OEM ROMs like ColorOS):
```bash
# Type a simple command (Termux must be foreground)
"$ADB" shell input text "pkg update"
"$ADB" shell input keyevent 66   # Enter

# Space in input = keyevent 62
"$ADB" shell input text "cp"
"$ADB" shell input keyevent 62
"$ADB" shell input text "/sdcard/server.py"
"$ADB" shell input keyevent 62
"$ADB" shell input text "~/server.py"
"$ADB" shell input keyevent 66

# For complex multi-line commands, push a script to /sdcard/:
"$ADB" push setup.sh /sdcard/setup.sh
"$ADB" shell "am broadcast -n com.termux/.app.RunCommandService \
  -a com.termux.RUN_COMMAND --es cmd 'sh /sdcard/setup.sh'"
```
**Pitfall**: `input text` can't handle special characters (`#`, `$`, `|`, `&`, `>`, `<`). Use scripts on `/sdcard/` for complex commands.

**Pitfall — Chinese characters crash `input text` on Android 16**:
```java
adb shell input text "情绪温度"
// → java.lang.NullPointerException: Attempt to get length of null array
```
Chinese characters in `adb shell input text` trigger a NullPointerException in Android 16's `InputShellCommand.sendText()`. Workaround: use English ASCII names, or set clipboard via Termux then paste:
```bash
adb shell "am broadcast -n com.termux/.app.RunCommandService \
  -a com.termux.RUN_COMMAND --es cmd 'echo -n text | termux-clipboard-set'"
# Then long-press the input field to paste
```

## Companion App Deployment

### GadgetBridge (Open-source smartwatch bridge)
- **Package**: `nodomain.freeyourgadget.gadgetbridge`
- **Source**: F-Droid at `https://f-droid.org/packages/nodomain.freeyourgadget.gadgetbridge/`
- **Direct APK**: `https://f-droid.org/repo/nodomain.freeyourgadget.gadgetbridge_<versionCode>.apk`
- **Latest**: 0.92.2 (251) as of 2026-07
- **Features**: notifications, activity tracking, music control, weather
- **Supported devices**: 500+ models from 72 vendors

### Termius (SSH client — proprietary, Play Store only)
- **Package**: `com.server.auditor.ssh.client`
- Cannot sideload; open Play Store via ADB intent instead (see section 7)

### 8. Check Database Access (No Root)
Without root, `/data/data/<pkg>/databases/` is inaccessible. Check what's possible:
```bash
# Try to run as app (fails on Android 10+ for non-debuggable apps)
\"$ADB\" shell \"run-as nl.appyhapps.healthsync ls -la /data/data/nl.appyhapps.healthsync/databases/\" 2>&1

# Try content providers — first find the authority
\"$ADB\" shell \"pm dump <pkg>\" | grep -i \"provider\\|authority\\|exported\" | head -20

# Then query
\"$ADB\" shell content query --uri content://<found-authority>/
```
If all fail, the app's local data is inaccessible without root.

### 9. Detect HMS SDK (Huawei Apps)
Huawei Mobile Services apps carry specific assets. Check via APK analysis:
```python
hms_indicators = [n for n in names if any(
    x in n.lower() for x in ['grs_sdk', 'hmsincas', 'hmsrootcas',
                              'huawei_drive', 'agconnect']
)]
```
Presence of HMS SDK = app connects to Huawei cloud, often with encrypted storage.

### 10. Commercial vs Open-Source Sourcing
| Type | Sideload | Reliable Source |
|------|----------|-----------------|
| Open-source | ✅ Direct APK | F-Droid repo / GitHub Releases |
| Commercial free | ⚠️ Rarely | APKPure (Cloudflare-prone) or ADB Play Store intent |
| Commercial paid | ❌ Not possible | Google Play intent only |

F-Droid URL: `https://f-droid.org/repo/<package>_<versionCode>.apk`

## APK Analysis: Identifying App Capabilities

From the APK's asset structure, you can identify:

| Asset Pattern | Indicates |
|---|---|
| `lib/arm64-v8a/libflutter.so` | **Flutter** app |
| `assets/flutter_assets/` | Flutter asset bundle |
| `assets/flutter_assets/assets/icons/` | Provider/service icons |
| `res/` | Android native resources |
| `META-INF/services/` | Java service providers |
| `play-services-*.properties` | Google Play Services usage |
| `classes.dex` + `classes2.dex` | Multi-dex app (complex) |

### Reading App Permissions (from dumpsys)
Permissions reveal core capabilities:
- `BLUETOOTH_CONNECT/BLUETOOTH_SCAN` → BLE device interaction
- `CAMERA` → photo/video capture
- `ACCESS_BACKGROUND_LOCATION` → location tracking
- `BODY_SENSORS/BODY_SENSORS_BACKGROUND` → health sensors
- `POST_NOTIFICATIONS` → notification mirroring
- `ACTIVITY_RECOGNITION` → step counting / motion

## Reference Files
- `references/huawei-fit4-gadgetbridge.md` — Complete Huawei Honor device list with pairing guide
- `references/kelivo-apk-analysis.md` — Full Kelivo APK analysis (providers, permissions, structure)

## Huawei Watch Fit 4 + GadgetBridge

- **Supported**: YES — listed as `huawei watch fit 4` / `huawei watch fit 4 pro`
- **Support level**: `feature most` (most features work) + `pair free` (no vendor account needed)
- **Supported Huawei models include**: Band 2–11, Watch 3/4/5, Watch GT series (GT/2/3/4/5/6), Watch Fit/Fit 2/3/4/5, Watch Ultimate/2, TalkBand B6
- **First-time setup**: Open GadgetBridge on phone → tap `+` → scan for device → pair

## Pitfalls
- APK download from F-Droid uses version code, not version name (e.g. 251 for v0.92.2)
- Commercial apps (Termius, etc.) rarely have downloadable APKs — always fall back to Play Store intent
- ADB install on Android 14+ may show additional security prompts on the phone
- APKPure, APKMirror, Uptodown are frequently blocked by Cloudflare — F-Droid is the most reliable for open-source APKs
- EasyOCR first call downloads a ~100MB model — use Tesseract for quick checks
- When pulling APK paths with special characters (`~~` `==`), wrap in quotes for ADB
- **Split APKs**: Some apps install with split APKs (base + split_config.arm64_v8a + split_config.zh + ...). Pull the base.apk for initial analysis; split APKs contain resources and platform-specific code.
- **HMS-encrypted storage**: Apps using Huawei HMS SDK may encrypt local SQLite databases — even with root the data may not be readable.
- **run-as no longer works**: On Android 10+, `run-as` only works for debuggable apps. Modern production apps are not debuggable, so this path is almost always blocked.
