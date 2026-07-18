---
name: wsl2-deployment
description: Deploy WSL2 on Windows 11, install Linux distributions, and set up Windows–WSL interop for agent/automation workloads.
trigger: When the user asks to install WSL2, set up WSL, deploy a Linux distribution, or move terminal/agent capabilities into WSL2 for better Windows control.
---

# WSL2 Deployment on Windows 11

## Prerequisites

| Check | Command |
|-------|---------|
| Windows version | `winver` or `(Get-WmiObject Win32_OperatingSystem).Version` |
| Virtualization in BIOS | `systeminfo \| findstr "Hyper-V"` — should detect VM monitor |
| Current WSL status | `wsl --status` (decode via iconv in MSYS — see below) |

Admin rights are **strongly recommended** but not strictly required for basic install (see non-admin path).

## Quick Install (Admin)

```powershell
# 1. Enable Windows features (requires admin)
dism /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart
dism /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart

# 2. Install WSL kernel + distro
wsl --install -d Ubuntu

# 3. Default to WSL2
wsl --set-default-version 2

# 4. REBOOT — feature activation requires restart
```

## Non-Admin Approach

When the current user is **not** an administrator:

1. Run `wsl --install -d Ubuntu` — features are queued for post-reboot activation
2. Run `wsl --install --no-distribution` to also queue Virtual Machine Platform
3. Both return: *"请求的操作成功。直到重新启动系统前更改将不会生效"*
4. **Reboot** — after restart, WSL2 should be functional without admin elevation
5. After reboot: `wsl --set-default-version 2`

### Admin Elevation Techniques (limited success)

| Method | Works without UAC? |
|--------|-------------------|
| `Start-Process -Verb RunAs` | ❌ Triggers UAC dialog; cannot automate |
| `schtasks /Create /RL HIGHEST` | ❌ Requires admin to create |
| `schtasks /Create /RU SYSTEM` | ❌ Requires admin to create |
| GUI: Win → "PowerShell" → Ctrl+Shift+Enter | ⚠️ Opens admin window, but UAC prompt appears first |
| `wsl.exe --install` (no admin) | ✅ Queues features, but needs reboot |

The most reliable path without admin is: **install commands → reboot → WSL is ready**.

## UTF-16LE Encoding in MSYS/bash

Windows tools (`wsl.exe`, `dism.exe`) output **UTF-16LE** text. When piped through MSYS/bash, the null bytes render as garbled binary. Decode with:

```bash
"/c/Windows/System32/wsl.exe" --status 2>&1 | iconv -f UTF-16LE -t UTF-8//IGNORE
```

Always pipe through `iconv` when running Windows native tools from the Hermes bash terminal.

## Verifying Installation

```bash
# List distros with WSL version
"/c/Windows/System32/wsl.exe" -l -v 2>&1 | iconv -f UTF-16LE -t UTF-8//IGNORE

# Run a Linux command
"/c/Windows/System32/wsl.exe" -- uname -a

# Check distro is running
"/c/Windows/System32/wsl.exe" -- ps aux
```

## Windows Control from WSL2

Once WSL2 is running, the agent can control Windows via:

| Method | Path | Example |
|--------|------|---------|
| Filesystem | `/mnt/c/` | `ls /mnt/c/Users/state/` |
| PowerShell from WSL | `powershell.exe` | `powershell.exe Get-Process` |
| cmd.exe from WSL | `cmd.exe /c` | `cmd.exe /c wsl --status` |
| Windows interop | direct.exe | Any Windows EXE on PATH runs from WSL |

See `references/windows-interop.md` for session-specific interop recipes.

## When WSL2 Is NOT Worth It

WSL2 does **not** improve Windows control capability if the system already has:
- Hermes bash terminal (MSYS/git-bash) with native Windows command access
- MCP computer-control for GUI automation (screen reading, clicking, OCR)
- Python/Node.js toolchains on Windows

**Key finding**: WSL2 can run Windows executables via `/mnt/c/` or direct `powershell.exe` calls, but the Windows bash terminal already does this natively. The MCP computer-control server (GUI automation) cannot run inside WSL2 — it requires direct Windows desktop access. WSL2 networking is also unreliable with VPN/WARP.

**Decision matrix**:

| Need | WSL2 helps? | Why |
|------|------------|-----|
| Run Linux-native tools (nmap, etc.) | ✅ | But installable on Windows too |
| Better Python environment | ❌ | Windows already has 3.11+ |
| Windows GUI control | ❌ | MCP computer-control only works on Windows side |
| Faster file I/O | ❌ | /mnt/c/ is slower than native NTFS |
| Network stability | ❌ | VPN/WARP causes DNS/HTTPS failures in WSL2 |
| Clean development sandbox | ✅ | Isolated Linux environment |

**Recommendation**: Skip WSL2 unless you need specific Linux-native tools that can't run on Windows.

## Project Status: ABANDONED (2026-07-02)

The Linux/WSL2 deployment project was evaluated and terminated. Files cleaned up:
- WSL2 Ubuntu distro unregistered
- Proxy forwarder script removed
- Scheduled task removed
- WSL2 apt proxy config removed

**Reason**: WSL2 does not provide significant capability improvement over the existing Windows bash + MCP computer-control setup. The MCP server (GUI automation) cannot run inside WSL2, and all Windows command execution is already available from the Windows bash terminal.

## Common Pitfalls

- **UAC is unbreakable**: No automated tool can click through a UAC prompt. Plan for it or use the non-admin path.
- **Reboot is mandatory**: DISM feature enablement *never* takes effect without restart.
- **MCP computer-control may crash**: After long-running GUI operations (e.g. waiting on UAC), the MCP server can become unreachable. Let it recover (~60s) or restart Hermes. **It does NOT survive reboots** — the MCP process must be restarted by Hermes after each reboot.
- **VPN/WARP breaks WSL2 networking**: If Cloudflare WARP or a VPN is running, WSL2 DNS resolves via WARP tunnel (198.18.0.x) but HTTPS connections time out. HTTP may work intermittently. Symptom: `curl http://...` works but `curl https://...` hangs. Fix: pause VPN before apt operations, or configure WSL2 to use Windows DNS directly.
- **FlClash/Meta Tunnel proxy binds to 127.0.0.1 only**: Clash-based proxies (FlClash) often bind to localhost (127.0.0.1:7890), making them unreachable from WSL2's virtual network (172.x.x.x). Workaround: run a Python port forwarder on the Windows host listening on 0.0.0.0 that relays to 127.0.0.1:7890, or reconfigure FlClash to listen on 0.0.0.0. Without this, WSL2 has no internet access when FlClash is the system proxy.
- **WSL1 vs WSL2**: Newer Windows defaults to WSL2, but if you see "WSL2 requires a kernel update", install the kernel package from `wsl --install --no-distribution`.
- **MSYS path issues**: Use `/c/Windows/System32/wsl.exe` (full path) instead of bare `wsl` in the Hermes bash terminal — PATH handling differs from native cmd/PowerShell.
