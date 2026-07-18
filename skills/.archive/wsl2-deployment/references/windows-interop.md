# Windows–WSL2 Interop Reference

> Session-specific findings from deploying WSL2 on Windows 11 (build 10.0.26200) for agent/automation workloads.

## System Baseline

- **OS**: Windows 11, version 10.0.26200 (Insider build), AMD64
- **User**: `state` (non-admin), on domain `statertly`
- **Shell**: Hermes runs in MSYS2/git-bash (POSIX syntax, NOT PowerShell)
- **Screen**: 2560×1600
- **WSL**: wsl.exe present at `C:\Windows\System32\wsl.exe`

## Initial State (before install)

`wsl --status` decoded via iconv:
```
默认版本: 2
当前计算机配置不支持 WSL1。
若要使用 WSL1，请启用"Windows Subsystem for Linux"可选组件。
WSL2 无法启动，因为此计算机上未启用虚拟化。
请确保计算机固件设置中"虚拟机平台"可选组件已启用，且虚拟化已开启。

启用"虚拟机平台"通过运行: wsl.exe --install --no-distribution
```

Two features were **missing**: `Microsoft-Windows-Subsystem-Linux` and `VirtualMachinePlatform`.

## UTF-16LE Decoding

All native Windows CLI tools (wsl.exe, dism.exe, findstr) output UTF-16LE. In MSYS/bash (Hermes terminal), this produces garbled binary with embedded null bytes. The reliable decode:

```bash
"/c/Windows/System32/wsl.exe" --status 2>&1 | iconv -f UTF-16LE -t UTF-8//IGNORE
```

## Admin Elevation Attempts

| Attempt | Result |
|---------|--------|
| `wsl.exe --install -d Ubuntu` from bash | Exit code 1 (garbled), actually queued features via DISM but needs reboot |
| `Start-Process -Verb RunAs` from run_command | Timed out 300s — UAC prompt never clicked |
| `schtasks /Create /RL HIGHEST` | "拒绝访问" — needs admin |
| `schtasks /Create` (no HIGHEST, future time) | ✅ Task created, ran as user, no elevation → same result as direct |
| GUI: Win → type "PowerShell" → Ctrl+Shift+Enter | ✅ Opened admin PowerShell, but UAC prompt blocked automation until manually confirmed |
| `dism /enable-feature` via run_command | Error 740 (needs elevation) |

## Verdict for Non-Admin Systems

1. Run `wsl --install -d Ubuntu` — queues feature activation
2. Run `wsl --install --no-distribution` — queues VM platform
3. Reboot — features become active
4. After reboot: WSL2 works, Ubuntu can be installed/started
5. No further admin required for normal WSL2 use

## MCP Computer-Control Stability

- The `computer-control` MCP server became unreachable after a 300s timeout on `Start-Process -Verb RunAs -Wait`
- Recovery required ~60-90s
- The server runs as a Python process (`~/AppData/Local/hermes/mcp-servers/computer-control.py`) and can crash under timeout stress
- **Does NOT survive reboots** — the MCP process must be restarted by Hermes after each reboot. If the MCP is unreachable after reboot, it means Hermes hasn't re-launched it yet.

## VPN/WARP Interference

When Cloudflare WARP or a VPN is running on Windows:

- WSL2 DNS resolves via the VPN tunnel (198.18.0.x range)
- `ping` works (ICMP passes through tunnel)
- `curl http://...` may work intermittently
- `curl https://...` and `apt update` time out (HTTPS handshake blocked by tunnel)
- **Workaround**: Pause VPN before apt operations, or configure WSL2 to use Windows host DNS by editing `/etc/resolv.conf` and adding `generateResolvConf = false` to `/etc/wsl.conf`

## Boot Errors After WSL2 Install

Installing WSL2 features can trigger:
- **VMSP service failure** ("系统资源不足") — transient, resolves after second reboot
- **VfpExt driver missing** — Virtual Machine Platform Extension, installs on first boot with WSL active
- **Nested Virtualization service** ("拒绝访问") — non-critical if VBS is not needed

These are informational, not blocking. WSL2 will still function correctly.
