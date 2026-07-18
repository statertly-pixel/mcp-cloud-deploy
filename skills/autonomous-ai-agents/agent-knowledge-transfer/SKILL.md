---
name: agent-knowledge-transfer
description: "Export agent knowledge (skills, memory, user profile, identity/soul) from a source agent instance and inject into a target agent — cross-platform knowledge sync for AI agents"
tags: [knowledge-transfer, export, adb, android, injection, sync]
category: autonomous-ai-agents
metadata:
  hermes:
    tags: [knowledge-transfer, export, adb, android, injection, sync]
    related_skills: [computer-control-fullstack, hermes-windows-setup]
---

# Agent Knowledge Transfer

Export a running agent's accumulated knowledge (skills, memory, user profile, identity) as a structured package and inject it into another agent — on a different device, platform, or agent framework.

## Knowledge Inventory

A complete agent knowledge export consists of:

| Component | Source | Format | Purpose |
|-----------|--------|--------|---------|
| **Skills** | `skill_view()` / `skills_list()` | `SKILLS_INDEX.json` + `skills/*.md` | Reusable task procedures the target agent can load |
| **Memory** | `memory` tool contents (system prompt MEMORY block) | `MEMORY.json` | Persistent notes about environment, workflows, tool quirks |
| **User Profile** | `memory` tool (user target) | `USER_PROFILE.json` | Who the user is: identity, preferences, medical, relationships |
| **Agent Identity** | Own identity/voice/tone (SOUL.md equivalent) | `SOUL.md` or `AGENT_SOUL.md` | The agent's name, core competencies, communication style |
| **Manifest** | Generated at export time | `MANIFEST.json` | Metadata: version, timestamp, source, content inventory |

## Standard Package Structure

```
<target_root>/                    # e.g. /sdcard/kelivo/ on Android
├── MANIFEST.json                 # Export metadata
├── SKILLS_INDEX.json             # All skills indexed by category
├── MEMORY.json                   # Memory entries + workflow knowledge
├── USER_PROFILE.json             # Complete user portrait
├── VIVICA_SOUL.md                # Agent identity definition (optional)
└── skills/                       # Individual skill briefs
    ├── architectural-board.md
    ├── video-editing.md
    └── ...
```

### MANIFEST.json Schema

```json
{
  "export_version": "1.0",
  "source": "Hermes Agent (AgentName)",
  "exported_at": "2026-06-27T...",
  "contents": {
    "skills": {"count": 63, "categories": 12},
    "memory_entries": 14,
    "user_profile": true
  },
  "target_app": "Kelivo (com.psyche.kelivo)"
}
```

### SKILLS_INDEX.json Entry Shape

```json
{
  "name": "architectural-board",
  "category": "creative",
  "description": "Create A3/A4 vertical architectural presentation boards..."
}
```

## Transport Methods

### Method 1: ADB over USB (Android)

**Prerequisites:** 
- USB Debugging enabled on phone (Developer Options)
- Phone connected via USB cable
- ADB installed: `winget install Google.PlatformTools`

**Windows ADB Path Pitfall:**
ADB is a native Windows exe. git-bash `/c/Users/...` paths do NOT work directly.
Use Python's `os.path.realpath()` to resolve the Windows path, then pass to `subprocess.run()`:

```python
import subprocess, os
ADB = r"C:\Users\...\platform-tools\adb.exe"
EXPORT = "/c/Users/state/kelivo_export"
real_path = os.path.realpath(EXPORT)  # resolves to C:\c\Users\state\...
# Now pass real_path to ADB push
r = subprocess.run([ADB, "push", os.path.join(real_path, "MANIFEST.json"), "/sdcard/kelivo/"], ...)
```

**Steps:**
```bash
# 1. Install ADB (if not present)
winget install Google.PlatformTools

# 2. Verify connection
adb devices -l
# → 8fbe5ac device product:PJE110 ...

# 3. Create target directory on phone
adb shell mkdir -p /sdcard/kelivo/skills

# 4. Push files (use Python subprocess for correct paths)
python3 -c "
import subprocess, os
ADB = r'C:\Users\...\platform-tools\adb.exe'
# ... push each file
"

# 5. Verify
adb shell find /sdcard/kelivo -type f | sort
```

**Limitations:**
- Non-debuggable apps: `run-as` won't work without root
- No root: can't write to `/data/data/<pkg>/` private data dir
- Solution: push to shared storage (`/sdcard/`), let the app read from there
- `adb backup` is deprecated and requires phone-side confirmation

### Method 2: MTP File Copy (Android)

Phone shows as a storage device in Windows Explorer.
Copy the export directory directly via file manager or:

```bash
# Copy to a path under This PC → Phone
cp -r /c/Users/state/kelivo_export/* "/mnt/Phone/kelivo/"
```

### Method 3: Network/HTTP Push

If the target agent exposes an HTTP endpoint (e.g. `adb forward tcp:8080 tcp:8080`):

```bash
# Forward phone port to local
adb forward tcp:8080 tcp:8080

# POST the export package
curl -X POST -H "Content-Type: application/json" \
  -d @SKILLS_INDEX.json http://localhost:8080/agent/skills
```

### Method 4: Cloud Archival via WebDAV

Backup Hermes data to any WebDAV-compatible cloud storage — Jianguoyun (坚果云), Nextcloud, ownCloud, etc. Useful for durable off-device archival and disaster recovery. Unlike Methods 1-3 (agent-to-agent sync), this is a backup/archive pattern with compression, timestamps, and cron scheduling.

**Prerequisites:**
- WebDAV server URL + username + password
- Python 3 (uses `urllib.request` — no extra deps)
- Hermes data directory (`%LOCALAPPDATA%/hermes/` on Windows, `~/.hermes/` on Linux/macOS)

**Compression strategy by data type:**

| Item | Raw | Strategy | Compressed |
|------|-----|----------|------------|
| `state.db` (SQLite session store) | ~80 MB | ZIP | ~35 MB |
| `skills/` (hundreds of files) | ~30 MB | tar.gz | ~10 MB |
| `memories/`, config, `.env`, SOUL.md | < 1 MB | Direct PUT | as-is |
| `sessions/` (JSON dumps) | ~3 MB | Direct PUT | as-is |

**WebDAV protocol notes:**
- **MKCOL** creates directories (201 = created, 405 = already exists)
- **PUT** uploads files (201 = created, 204 = updated)
- **PROPFIND** lists directory contents | **DELETE** removes a resource
- Auth: `Authorization: Basic <base64(user:pass)>`

**Common pitfalls:**
- **`upload_tree` URL prefix loss** — when uploading a subdirectory to a prefixed path (e.g. `backup_dir/memories/`), every recursive file URL must include the prefix. Building from `os.path.relpath()` alone drops it. Fix: `file_url = url_prefix + "/" + f`, `sub_url = url_prefix + "/" + d + "/"`.
- **MKCOL nesting** — create parent dirs top-down before MKCOL on children.
- **Large-file timeouts** — state.db takes 30-60s; set PUT timeout ≥ 300s.
- **Many small files** — compress dirs before upload to avoid per-file overhead (skills/ has 500+ files). Use tar.gz for dirs, ZIP for single large DB files.
- **SQLite WAL** — `state.db-wal` may be dirty during backup. Best to back up when Hermes is idle or use the `.backup` SQLite command.

**Reference file** with a complete Python backup script template and cron scheduling: `references/webdav-backup.md`.

## Verification

After transfer, verify on the target:

```bash
# Count files
adb shell "find /sdcard/kelivo -type f | wc -l"

# Check sizes
adb shell "ls -lh /sdcard/kelivo/"

# Spot-check a skill
adb shell "head -5 /sdcard/kelivo/skills/architectural-board.md"
```

## Pitfalls

- **ADB path resolution on Windows**: git-bash paths `/c/Users/...` need `os.path.realpath()` when passed to native `.exe` tools
- **Non-debuggable apps**: can't use `run-as`; target app must read from shared storage
- **Scoped storage (Android 11+)**: `/sdcard/Android/data/<pkg>/` may not be accessible; use `/sdcard/<app-name>/` instead
- **adb backup deprecated**: requires phone unlock + confirmation — not suitable for automation
- **Format mismatch**: the target agent may not understand the JSON schema; adjust per app docs
- **No root**: cannot inject into private app data dirs directly

## Agent Identity (SOUL.md)

Include a `VIVICA_SOUL.md` (or `AGENT_SOUL.md`) that defines:
- The agent's name and origin
- Core competency domains
- Communication style preferences
- Key behavioral rules (e.g. "no hallucination", "verify before stating")
- Relationship to the user

This gives the target agent context about who "Vivica" is and how she operates.
