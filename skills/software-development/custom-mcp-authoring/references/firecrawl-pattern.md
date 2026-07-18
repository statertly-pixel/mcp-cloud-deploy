# Firecrawl-Compatible REST API (Lightweight Local Server)

When you need a web scraping API for mobile agents (Kelivo, etc.) and the full Firecrawl stack (Redis + Postgres + Rust + pnpm) is too heavy, build a lightweight Python server implementing the Firecrawl v2 protocol. It's API-compatible with `firecrawl-py` SDK and `firecrawl` CLI — both accept `api_url` parameter to point at your local server.

## Architecture

```
Mobile Agent (Kelivo)           Firecrawl Local (:8938)
     │                                  │
     │ POST /v2/scrape {"url":"..."}    │
     │─────────────────────────────────▶│  httpx.get(url)
     │                                  │  BeautifulSoup → markdownify
     │◀─────────────────────────────────│  {"success":true, "data":{...}}
     │                                  │
     │ POST /v2/search {"query":"..."}  │
     │─────────────────────────────────▶│  DuckDuckGo HTML search
     │◀─────────────────────────────────│  {"success":true, "data":{"web":[...]}}
     │                                  │
     │ POST /v2/map {"url":"..."}       │
     │─────────────────────────────────▶│  sitemap.xml or <a href> parsing
     │◀─────────────────────────────────│  {"success":true, "links":[...]}
```

## Endpoints

| Endpoint | Method | Request | Response |
|----------|--------|---------|----------|
| `/v0/health` | GET | — | `{"status":"ok","version":"0.2.0"}` |
| `/v2/scrape` | POST | `{"url":"...", "formats":["markdown"], "onlyMainContent":false, "timeout":30000}` | `{"success":true, "data":{"markdown":"...", "html":"...", "metadata":{...}}}` |
| `/v2/search` | POST | `{"query":"...", "limit":5, "sources":["web"]}` | `{"success":true, "data":{"web":[{"url":"...","title":"...","description":"..."}]}}` |
| `/v2/map` | POST | `{"url":"...", "limit":100, "search":"optional filter"}` | `{"success":true, "links":[{"url":"..."}]}` |
| `/v1/scrape` | POST | Same as v2 | Same format |
| `/v1/search` | POST | Same as v2 | Same format |
| `/v1/map` | POST | Same as v2 | Same format |

## Tech Stack

- **Server:** FastAPI + uvicorn
- **HTTP Client:** httpx (follow redirects, custom User-Agent rotation)
- **HTML Parsing:** BeautifulSoup (lxml parser)
- **HTML→Markdown:** markdownify (ATX headings, strip images/video)
- **Search:** DuckDuckGo HTML (`https://html.duckduckgo.com/html/`) — free, no API key
- **Auth:** Optional API key via `Authorization: Bearer <key>` or `x-api-key` header

## DuckDuckGo Search Detail

The HTML search endpoint (`/html/`) returns clean `<div class="result">` elements. Extract links and clean DDG redirect URLs:

```python
import urllib.parse

def clean_ddg_url(url: str) -> str:
    """Extract real URL from DuckDuckGo redirect links."""
    if "duckduckgo.com/l/?uddg=" in url or url.startswith("//duckduckgo.com"):
        parsed = urllib.parse.urlparse(url)
        qs = urllib.parse.parse_qs(parsed.query)
        if "uddg" in qs:
            return urllib.parse.unquote(qs["uddg"][0])
    return url

# Extract from HTML
soup = BeautifulSoup(html_text, "lxml")
for result_div in soup.select("div.result"):
    a_tag = result_div.select_one("a.result__a")
    raw_url = a_tag.get("href", "")
    url = clean_ddg_url(raw_url)
    title = a_tag.get_text(strip=True)
    snippet = result_div.select_one("a.result__snippet")
    description = snippet.get_text(strip=True) if snippet else ""
```

## Scrape Content Extraction

```python
from bs4 import BeautifulSoup
from markdownify import markdownify as md

def html_to_markdown(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript", "iframe", "svg", "nav", "footer"]):
        tag.decompose()
    clean_html = str(soup)
    return md(clean_html, heading_style="ATX", strip=["img", "video", "audio"])
```

Metadata extraction from `<title>`, `<meta name="description">`, `<meta property="og:*">`, `<html lang="...">`.

## Map: Link Discovery

Two strategies, tried in order:
1. **Sitemap:** Fetch `/sitemap.xml` or `/sitemap_index.xml`, parse `<loc>` tags
2. **HTML scraping:** Parse all `<a href>` on the page, resolve relative URLs, filter to same-domain

```python
# Resolve relative URLs
def resolve_href(base: str, href: str) -> str:
    if href.startswith("/"):
        return base.rstrip("/") + href
    elif href.startswith("http"):
        return href
    elif href.startswith("//"):
        return "https:" + href
    else:
        return base.rstrip("/") + "/" + href.lstrip("/")
```

## Connecting the SDK / CLI

```bash
# CLI
firecrawl --api-url http://192.168.1.88:8938 scrape https://example.com
firecrawl --api-url http://192.168.1.88:8938 search "python" --limit 3
firecrawl --api-url http://192.168.1.88:8938 map https://example.com

# Python SDK
from firecrawl import Firecrawl
fc = Firecrawl(api_url="http://192.168.1.88:8938")
doc = fc.scrape("https://example.com")
search_result = fc.search("python", limit=3)
map_result = fc.map("https://example.com", limit=10)
```

## Deployment (Windows Auto-Start)

Add to `start_mcp_all.bat`:

```batch
start "Firecrawl-API" /REALTIME /MIN "C:\path\to\venv\Scripts\pythonw.exe"
    hermes-mcp\firecrawl_local\firecrawl_server.py --port 8938
```

Key: use the Hermes venv's `pythonw.exe` (where deps are installed), not system Python.

## Limitations vs. Official Firecrawl

| Feature | Official | Local |
|---------|----------|-------|
| JS rendering (Playwright) | ✅ | ❌ |
| Anti-bot proxy rotation | ✅ | ❌ |
| Async crawl queue | ✅ | ❌ (sync only) |
| Search backend | Custom index | DuckDuckGo |
| Structured extraction (LLM) | ✅ | ❌ |
| Credited billing | ✅ | ❌ (free) |

For simple content fetching + search where JS rendering isn't needed, the local version covers ~80% of use cases.
