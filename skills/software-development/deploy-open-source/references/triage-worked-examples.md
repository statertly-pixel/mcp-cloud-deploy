# Triage Worked Examples: Use vs. Rebuild

## Example 1: p5Catalyst → Wallpaper Factory

### Situation
User asked to replicate [p5Catalyst](https://multitude-amsterdam.github.io/p5Catalyst/) — "生成式海报/壁纸工厂, 6 参数, 3 版式, PNG 导出, 种子复现."

### Assessment
| Layer | Finding |
|-------|---------|
| **What it is** | A GUI wrapper framework that wraps p5.js sketches with panels, undo/redo, resolution presets, FFmpeg export |
| **The demo shown** | CircleGen — one specific generative sketch built *on top of* p5Catalyst |
| **Dependencies** | p5.js ^2.0.3, TypeScript, Vite, @ffmpeg/ffmpeg (WASM), jszip |
| **Gating issues** | FFmpeg requires `Cross-Origin-Embedder-Policy: require-corp` + `Cross-Origin-Opener-Policy: same-origin` headers — breaks simple file:// serving, needs a configured dev server |
| **User's actual goal** | "做 6 个参数、3 套版式、PNG 导出和随机种子复现" — not "build a p5.js wrapper framework" |

### Triage decision → Rebuild
**Rationale:** p5Catalyst is a framework for *making tools*, not a tool itself. The user wanted the *experience* of CircleGen (generative poster factory) — not a TypeScript/Vite/FFmpeg project to maintain. Everything they asked for fits in one HTML file with p5.js from CDN.

### What was built
- **Single file:** `index.html` (19KB, self-contained)
- **6 parameters:** density, scale, rotation, warp, layers, alpha (sliders)
- **3 layouts:** Geometric (matrix shapes), Organic (Perlin noise blobs), Grid (tiled cells)
- **Export:** PNG at canvas resolution + A3 300DPI (3508×4961) via `createGraphics()`
- **Seed reproducibility:** Mulberry32 PRNG replaces `Math.random()` during draw
- **Zero install:** double-click `index.html` — CDN loads p5.js
- **Download verified:** `wallpaper-42.png` (136KB) saved via `saveCanvas()`

### Key lessons
- **Framework vs. experience:** When the user links a *demo* page, the demo is the goal, not the framework underneath it
- **COEP/COOP headers are a red flag:** Any project using SharedArrayBuffer or FFmpeg WASM will demand HTTP header configuration that breaks simple file:// or basic dev-server usage
- **Build step vs. no build step:** If the user's goal is achievable without Node/npm, prefer the zero-build path
- **Seed encoding in filename:** Name exported files `wallpaper-{seed}.png` so reproduction only requires noting the seed
- **Parameter design:** 6 well-chosen continuous parameters give more expressive range than 20 toggle switches

## Example 2: Firecrawl → Lightweight Python API

### Situation
User asked to deploy [Firecrawl](https://github.com/firecrawl/firecrawl) on their Windows computer so their mobile AI agent (Kelivo on Android) could use it for web scraping.

### Assessment
| Layer | Finding |
|-------|---------|
| **What it is** | Full-stack web scraping API (search, scrape, crawl, map) with JS rendering, anti-bot measures, LLM-ready output |
| **Dependencies** | Docker (optional), PostgreSQL, Redis, Rust, pnpm, Node.js v20+ |
| **Install methods** | Docker Compose (recommended), or manual: pnpm install + Redis + PostgreSQL |
| **Gating issues** | No Docker on Windows; manual install requires Redis + PostgreSQL + Rust — each a significant Windows install |
| **User's actual goal** | "Run a web scraping API that my agent on the phone can use" — not "operate the full Firecrawl infrastructure" |
| **Available alternatives** | SDK already installed (`firecrawl-py`); CLI installed (`firecrawl-cli`); both need an API endpoint |

### Triage decision → Rebuild
**Rationale:** The user had the `firecrawl-py` SDK already installed (v4.32.1). The full Firecrawl stack (Redis + Postgres + Rust + pnpm) would take hours to set up on Windows and consume significant resources. The only thing needed was an API endpoint they could point the SDK/CLI at. A lightweight Python server implementing the Firecrawl v2 API protocol (endpoints POST /v2/scrape, /v2/search, /v2/map) with httpx + BeautifulSoup + markdownify delivers 90% of the value with zero infrastructure overhead.

### What was built
- **Single file:** `firecrawl_server.py` (~500 lines) using FastAPI + uvicorn
- **Endpoints implemented:** `POST /v2/scrape` (URL → markdown), `POST /v2/search` (query → results via DuckDuckGo), `POST /v2/map` (URL → same-domain links via sitemap or HTML parsing)
- **v1 compatibility:** Added `/v1/scrape`, `/v1/search`, `/v1/map` aliases
- **No API key needed** (optional `--api-key` flag for auth)
- **Port 8938**, listening on `0.0.0.0` for LAN access
- **Auto-start:** Added to existing MCP startup script (`start_mcp_all.bat`)

### Verification
```bash
# firecrawl CLI connects directly
firecrawl --api-url http://192.168.1.88:8938 scrape https://example.com

# Python SDK works with custom api_url
from firecrawl import Firecrawl
fc = Firecrawl(api_url="http://192.168.1.88:8938")
doc = fc.scrape("https://example.com")
search = fc.search("python", limit=3)
m = fc.map("https://example.com", limit=10)
```

### Key lessons
- **DuckDuckGo HTML search** (`https://html.duckduckgo.com/html/`) is a free, no-API-key search backend. Its `div.result` → `a.result__a` (href) structure is parseable with BeautifulSoup. Clean DDG redirect URLs (`//duckduckgo.com/l/?uddg=...`) with `urllib.parse.parse_qs`.
- **Firecrawl v2 API format:** `POST /v2/scrape` with `{"url": "..."}` returns `{"success": true, "data": {"markdown": "...", "html": "...", "metadata": {...}}}`. `POST /v2/search` returns `{"success": true, "data": {"web": [{"url": "...", "title": "...", "description": "..."}]}}`. `POST /v2/map` returns `{"success": true, "links": [{"url": "..."}]}`.
- **SDK/CLI compatibility:** Both `firecrawl-py` SDK and `firecrawl-cli` accept `api_url` parameter. The SDK uses v2 underneath and is fully backward compatible.
- **pythonw vs python:** On Windows, use Hermes venv's `pythonw.exe` for background services that don't need a console window. The main `start_mcp_all.bat` uses `pythoncore-3.14-64\pythonw.exe`; if deps are only in the Hermes venv, point to `...\hermes-agent\venv\Scripts\pythonw.exe` instead.
