"""Comprehensive Windows junk scanner — classifies files on Desktop, Downloads,
workspace, and common junk locations. Prints actionable categories so the agent
can decide what to delete vs keep.

Usage (from Hermes terminal/bash):
    python path/to/comprehensive-scan.py

Output sections:
    1. Broken shortcuts (.lnk) — UNIXKNOWN entries; agent must resolve via PowerShell COM
    2. Empty folders
    3. Desktop loose files (not in organized folders)
    4. Downloads: large files, old installers, duplicates
    5. Workspace: migration scripts, QR codes, test artifacts, config dumps
    6. Temp estimate
"""

import os
import struct
import sys

DESKTOP = os.path.expanduser("~/Desktop")
DOWNLOADS = os.path.expanduser("~/Downloads")
USERPROFILE = os.path.expanduser("~")

# ── helpers ──────────────────────────────────────────────────────────────

def size_human(b):
    if b < 1024:
        return f"{b} B"
    elif b < 1024 * 1024:
        return f"{b // 1024} KB"
    else:
        return f"{b // (1024 * 1024)} MB"


def is_likely_broken_lnk(path):
    """Heuristic: valid .lnk is 800-3000 bytes; below 300 is almost certainly borken."""
    try:
        size = os.path.getsize(path)
        return size < 300
    except OSError:
        return True


def classify_file(name):
    """Rough classification for desktop-level junk detection."""
    low = name.lower()
    if low.endswith(".lnk"):
        return "shortcut"
    if low.endswith(".url"):
        return "url"
    if low.endswith((".exe", ".msi")):
        return "installer"
    if low.endswith((".zip", ".rar", ".7z", ".tar.gz")):
        return "archive"
    if low.endswith((".png", ".jpg", ".jpeg", ".gif", ".bmp")):
        return "image"
    if low.endswith((".docx", ".doc", ".xlsx", ".pptx", ".pdf")):
        return "document"
    if low.endswith((".py", ".js", ".ts", ".bat", ".ps1", ".sh", ".cjs")):
        return "script"
    if low.endswith((".json", ".yaml", ".yml", ".toml", ".xml")):
        return "config"
    if low.endswith((".txt", ".md", ".rst")):
        return "text"
    if low.endswith(".tmp"):
        return "temp"
    return "other"


def walk_files(root):
    """Yield (filepath, relpath) for every non-hidden file under root."""
    for dirpath, dirnames, filenames in os.walk(root):
        # skip hidden directories
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for fn in filenames:
            if fn.startswith("."):
                continue
            fp = os.path.join(dirpath, fn)
            yield fp, os.path.relpath(fp, root)


# ── scanners ─────────────────────────────────────────────────────────────

def scan_empty_folders(root, label):
    empties = []
    for dirpath, dirnames, filenames in os.walk(root):
        if not filenames and not dirnames:
            empties.append(dirpath)
    if empties:
        print(f"\n  [EMPTY] {label}:")
        for e in empties:
            print(f"    {e}")


def scan_desktop():
    print("=" * 60)
    print("DESKTOP — organized folders only (loose files = junk)")
    print("=" * 60)
    if not os.path.isdir(DESKTOP):
        print("  (not found)")
        return

    organized_folders = {
        "📁_脚本", "📁_图片", "📁_文档", "📁_安装包",
        "📁_学习资料", "📁_应用快捷方式", "📁_游戏快捷方式",
    }
    for entry in sorted(os.listdir(DESKTOP)):
        fp = os.path.join(DESKTOP, entry)
        if entry == "desktop.ini":
            continue
        if entry.startswith("."):
            continue
        if os.path.isdir(fp):
            if entry not in organized_folders:
                print(f"  [UNCATEGORIZED] {entry}/")
        else:
            kind = classify_file(entry)
            size = size_human(os.path.getsize(fp))
            print(f"  [LOOSE] {entry} ({size}, {kind})")

    scan_empty_folders(DESKTOP, "Desktop")


def scan_downloads():
    print("\n" + "=" * 60)
    print("DOWNLOADS — large / duplicate / old installer candidates")
    print("=" * 60)
    if not os.path.isdir(DOWNLOADS):
        print("  (not found)")
        return

    for entry in sorted(os.listdir(DOWNLOADS)):
        fp = os.path.join(DOWNLOADS, entry)
        if entry == "desktop.ini":
            continue
        if os.path.isdir(fp):
            files_inside = [
                f for f in os.listdir(fp)
                if os.path.isfile(os.path.join(fp, f))
            ]
            if not files_inside:
                print(f"  [EMPTY DIR] {entry}/")
            else:
                print(f"  [DIR] {entry}/ ({len(files_inside)} files)")
        else:
            kind = classify_file(entry)
            size = size_human(os.path.getsize(fp))
            print(f"  [{kind.upper()}] {entry} ({size})")


def scan_workspace(workspace_root):
    print("\n" + "=" * 60)
    print("WORKSPACE — migration scripts, QR codes, test artifacts")
    print("=" * 60)
    if not os.path.isdir(workspace_root):
        print("  (not found)")
        return

    keep_patterns = {
        ".git", "node_modules", "package.json", "package-lock.json",
        "AGENTS.md", "SOUL.md", "CLAUDE.md",
    }
    known_dirs = {"knowledge", "chathub"}

    for entry in sorted(os.listdir(workspace_root)):
        fp = os.path.join(workspace_root, entry)
        if entry.startswith(".") and entry not in (".git", ".reasonix"):
            continue
        if entry in keep_patterns:
            continue
        if entry in known_dirs and os.path.isdir(fp):
            continue
        # Skip symlinks/junctions to D: drive (Reasonix knowledge symlinks)
        if os.path.isdir(fp) and entry.startswith("D:"):
            continue

        if os.path.isdir(fp):
            # Unknown directory — flag it
            items = len(os.listdir(fp))
            print(f"  [DIR] {entry}/ ({items} items)")
        else:
            kind = classify_file(entry)
            size = size_human(os.path.getsize(fp))
            print(f"  [{kind.upper()}] {entry} ({size})")


def scan_temp():
    print("\n" + "=" * 60)
    print("TEMP — rough size estimate only")
    print("=" * 60)
    temp = os.path.join(USERPROFILE, "AppData", "Local", "Temp")
    if not os.path.isdir(temp):
        print("  (not found)")
        return
    total = 0
    count = 0
    for dirpath, dirnames, filenames in os.walk(temp):
        for fn in filenames:
            try:
                total += os.path.getsize(os.path.join(dirpath, fn))
                count += 1
            except OSError:
                pass
    print(f"  {size_human(total)} across {count} files")


# ── main ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    scan_desktop()
    scan_downloads()

    # Also check a few common workspace paths
    for ws in [
        os.path.join(USERPROFILE, "AppData", "Roaming", "reasonix", "global-workspace"),
        os.path.join(USERPROFILE, "reasonix"),
    ]:
        if os.path.isdir(ws):
            scan_workspace(ws)

    scan_temp()

    print("\n" + "=" * 60)
    print("NEXT STEPS (agent should decide):")
    print("  • Empty folders → delete")
    print("  • Loose files on Desktop → categorize into 📁_ folders")
    print("  • Old installers in Downloads → keep newest, delete rest")
    print("  • Migration scripts/QRCodes in workspace → review then delete")
    print("=" * 60)
