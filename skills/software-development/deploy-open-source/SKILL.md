---
name: deploy-open-source
description: >
  Evaluate, install, and configure open-source projects from GitHub (or other
  sources) when the user provides a URL and asks you to look at it, try it,
  deploy it, or decide if it's useful. Covers the full cycle: understand what
  the project does → check requirements → install per its docs → configure →
  verify it works.
version: 1.2.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [deployment, open-source, oss, evaluate, install, windows]
    related_skills: [github-repo-management, spike]
triggers:
  - project URL + evaluate/install/deploy/look at/try/审阅/看看/部署
  - "check out this repo"
  - "deploy this project"
  - "is this useful? install it"
  - "帮我看看这个项目/仓库/工具"
  - "如果有用就部署它"
  - "review this repo"
  - "try out this tool"
category: software-development
---

# Deploy Open-Source Projects

Evaluate, install, and verify open-source tools from GitHub (or other sources).

## Workflow

### 1. Evaluate the project

Before installing, understand what you're dealing with:

- **Read the README** — fetch the raw markdown (`curl -sL https://raw.githubusercontent.com/...`) or browse the GitHub page. Understand: what it does, who it's for, key features.
- **Check scale** — stars, forks, last commit date, issue/PR activity. Active well-maintained projects are safer bets.
- **Spot requirements** — Python version, Node.js, system packages, API keys, paid services.
- **Identify install methods** — `pip install`, `npm install -g`, `pipx`, Docker, binary download, build from source.
- **Note license** — MIT vs GPL vs proprietary matters for downstream use.

### 1b. Triage: Use or Rebuild

After evaluating, decide: should you install and configure the project, or build a lightweight alternative? **This decision is often more valuable than blindly installing.**

**Use the project as-is when:**
- It directly solves the user's stated problem
- Dependencies are manageable in the user's environment
- The project's value comes from ongoing updates, community, or compatibility with other tools
- The user said "deploy this" or "try this tool"

**Rebuild / extract core experience when:**
- The project is a framework/wrapper and the user wants the *experience* (e.g. "make generative posters"), not the framework
- Dependencies are heavy relative to the core value — Docker, FFmpeg WASM + COEP headers, TypeScript build chain, paid API keys
- The core functionality fits in a single file under 50KB with zero build step
- The user's request is a specific demo/example built *on top of* the project, not the project itself
- The project has blockers that would take longer to fix than to rebuild (config hell, version conflicts, cross-origin restrictions, platform assumptions)

**Decision framework:**
1. What does the user actually want? (the *experience*, the *platform*, or the *technology*?)
2. What does the project require? (inventory every dependency + config step + gotcha)
3. What's the shortest path to the desired outcome? (install? copy one file? start from scratch?)
4. If rebuilding: what's the minimal feature set that delivers 80% of the value?

**When in doubt, present the triage to the user:** "I can [install the full project (requires X, Y, Z)] or [build a lightweight version that does A, B, C]. Which path?"

See `references/triage-worked-examples.md` for real session examples.

### 2. Check your environment

Map project requirements against what's available:

```bash
which python3 python pip node npm uv gh 2>/dev/null
python3 --version  # watch out: may be Microsoft Store alias on Windows
npm --version
```

**Windows `python3` pitfall**: On Windows, `python3` may resolve to the Microsoft Store shim (check if `which python3` shows `...WindowsApps\python3.exe`). If so:
- Use the real Python: `python` (if pip maps to it), or `py -3` (Python Launcher)
- Or use `uv` which is pre-installed on Hermes and can create/manage venvs independently
- Or use `pip` (which is the Hermes venv's pip, pointing to Python 3.11)

```bash
# Recommended: create a dedicated venv with uv
uv venv ~/.tool-name-venv --python 3.11
source ~/.tool-name-venv/Scripts/activate  # Windows (git-bash)
source ~/.tool-name-venv/bin/activate      # Linux/macOS
```

### 3. Install per project docs

Follow the project's install guide. Prefer isolation:

| Install method | When to use |
|---------------|-------------|
| `pipx install <pkg>` | CLI tools you want globally available |
| `uv pip install <pkg>` (in venv) | Libraries or tools used from this session |
| `pip install <pkg>` (in venv) | Same as uv, when uv-less |
| `npm install -g <pkg>` | Node.js CLI tools |
| Binary download | When a portable executable is offered (preferred on Windows over GUI installers) |
| Docker | Complex dependency trees, or when you don't want host contamination |

**For GitHub-hosted projects without a package manager release:**

```bash
# Install from GitHub archive URL
uv pip install "https://github.com/owner/repo/archive/main.zip"
# or
pip install "https://github.com/owner/repo/archive/main.zip"
```

**On Windows — GUI installer workaround:** If the project offers an MSI/exe installer, prefer the portable/zip version when available. `msiexec /i file.msi /quiet /norestart` can hang in git-bash — use the zip version instead.

### 4. Configure

Run any post-install setup the project requires:

- Auth/login (API keys, token configuration, cookie setup)
- Config file creation (`~/.tool-name/config.yaml`)
- System integration (PATH updates, MCP registrations, skill file installation)
- Backend/service configuration

### 5. Verify

Always run the project's health check / doctor command if it has one:

```bash
tool-name doctor       # check channel/platform status
tool-name --version    # confirm installed version works
tool-name help         # verify CLI is available
```

Test basic functionality with a simple command. Report the real output to the user.

## Pitfalls

- **Windows `python3` → Microsoft Store**: Check with `which python3`. If it shows `WindowsApps\python3.exe`, that's the Store shim, not a real Python. Use `python`, `py -3`, `uv`, or the Hermes venv's Python instead.
- **Windows GUI installers**: `msiexec` in git-bash may hang waiting for GUI interaction. Prefer portable/zip/portable releases. Extract to `~/bin/` (which is in git-bash's PATH) or a dedicated directory added to PATH.
- **npm global packages on Windows**: `npm install -g <pkg>` installs to `%APPDATA%\npm\` which may or may not be in PATH depending on the shell. After installing, check with `which <cmd>`.
- **PATH not refreshed**: After installing new binaries, the current shell may not find them. Either start a new terminal, or explicitly call the full path (`~/bin/tool` or `~/.local/bin/tool`).
- **Project README docs assume Linux**: Many OSS docs show `apt install`, `brew install`, or `pip3` commands. Adapt to Windows/MSYS2 equivalents: use `npm`, `uv`, or portable downloads where Linux package managers are assumed.
- **Don't pollute project workspace**: Install tools to dedicated directories (`~/.tool-name/`, `~/.local/bin/`, `~/bin/`), not inside the user's project directory. The README says to add a skill? Put it in the agent's skills directory (`~/.agents/skills/`), not `./`.

## Reference: Agent-Reach Deployment (Windows example)

The complete deployment of [Agent-Reach](https://github.com/Panniantong/Agent-Reach) on Windows demonstrated this workflow end-to-end:

### Steps taken
```bash
# 1. Evaluate: read README, understand 13-platform internet capability layer
# 2. Check env: python3=Microsoft Store shim, but uv and node available
# 3. Create dedicated venv with uv (bypasses python3 alias)
uv venv ~/.agent-reach-venv --python 3.11
source ~/.agent-reach-venv/Scripts/activate

# 4. Install from GitHub archive
uv pip install "https://github.com/Panniantong/agent-reach/archive/main.zip"

# 5. Run built-in installer
agent-reach install --env=auto

# 6. Install missing deps (gh CLI portable, mcporter via npm)
curl -sL https://github.com/cli/cli/releases/download/v2.70.0/gh_2.70.0_windows_amd64.zip -o /tmp/gh.zip
unzip -o /tmp/gh.zip -d /tmp/gh-extract
cp /tmp/gh-extract/bin/gh.exe ~/bin/
npm install -g mcporter
mcporter config add exa https://mcp.exa.ai/mcp

# 7. Configure yt-dlp JS runtime on Windows
mkdir -p ~/AppData/Roaming/yt-dlp
echo '--js-runtimes node' >> ~/AppData/Roaming/yt-dlp/config

# 8. Verify
agent-reach doctor  # → 6/13 channels active
```

### Result
- **6/13 channels activated** with zero config: web (Jina Reader), YouTube, Exa search, RSS, V2EX, B站
- **gh CLI** installed as portable (no MSI), needs `gh auth login` for full access
- **Skill installed** at `~/.agents/skills/agent-reach/SKILL.md` — the agent can now reference platform-specific commands

### Key lessons for this project
- Agent-Reach's `install` command auto-detects local vs server, installs deps, and registers an agent skill
- The `doctor` command is the canonical health check — run it first after install and again after any configuration change
- Optional channels (Twitter, Reddit, XiaoHongShu) require user-provided cookies; ask the user explicitly

## Reference: CDP-Based MCP Bridge Deployment (Windows)

When deploying a **Chrome DevTools Protocol (CDP) MCP server** like [chrome-mcp-bridge](https://github.com/AZHi-xinxin/chrome-mcp-bridge) on Windows:

### Architecture

```
MCP Client → HTTP :9224 → MCP Bridge (Python) → WebSocket CDP :9223 → Chrome
```

The bridge is a pure Python stdlib server (no mcp SDK) that:
- Receives MCP JSON-RPC via HTTP POST (streamableHttp on root path)
- Translates to CDP commands via WebSocket (`websocket-client`)
- Injects JavaScript for page content extraction

### Install dependencies

```bash
python3 -m pip install websocket-client
```

Check it's available with clean PYTHONPATH:
```bash
python3 -c "import websocket; print(websocket.__file__)"
```

### Start Chrome with remote debugging

Chrome must run with CDP flags. Use a **separate profile** to avoid disrupting the user's existing Chrome:

```batch
"C:\Program Files\Google\Chrome\Application\chrome.exe" ^
  --remote-debugging-port=9223 ^
  --remote-allow-origins=* ^
  --user-data-dir="C:\path\to\chrome-profile" ^
  --no-first-run --no-default-browser-check --restore-last-session
```

Flags explained:
- `--remote-debugging-port=9223` — enables CDP on port 9223
- `--remote-allow-origins=*` — **required** to allow WebSocket connections
- `--user-data-dir=<dir>` — separate profile (doesn't touch existing Chrome data)
- `--restore-last-session` — preserves tabs between restarts

### Verify CDP is working

```bash
curl http://127.0.0.1:9223/json | python3 -m json.tool
```

Should return a list of open tabs with `webSocketDebuggerUrl` entries.

### Build or download the bridge

The bridge is a single Python file. Either:
- Copy from [chrome-mcp-bridge](https://github.com/AZHi-xinxin/chrome-mcp-bridge) tutorial appendix
- Or write your own ~200-line server using `http.server` + `websocket` (see custom-mcp-authoring skill)

### Start the bridge

```bash
python3 chrome_mcp_bridge.py
```

Verify:
```bash
curl -X POST http://127.0.0.1:9224/ \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
```

### Known Issues

**Content extraction returns "(无法提取页面内容)"** — This happens when:
1. **Wrong tab**: Bridge opens a new tab for navigation but `get_active_tab()` returns the first page tab (a different one). Fix: track the WebSocket URL across navigate → content calls, use the same tab for both.
2. **Page not fully loaded**: `Page.navigate` returns immediately, but DOM isn't ready. Fix: poll `document.readyState` until "complete" before extracting.
3. **Runtime context not enabled**: Must call `Runtime.enable` before `Runtime.evaluate`. Fix: always send both `Page.enable` and `Runtime.enable` before evaluation.

### Kelivo config

```json
{
  "type": "streamableHttp",
  "baseUrl": "http://192.168.1.88:9224"
}
```

Use separate ports for different MCP services:
- Gateway (computer-control): `:8932`
- Chrome bridge: `:9224`
