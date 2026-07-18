# Firecrawl Local MCP — Pure Python Alternative

When Firecrawl Cloud is IP-blocked or unavailable, build a lightweight local MCP server providing the same `scrape`, `search`, `map`, `extract`, `parse` tools using Python stdlib + BeautifulSoup.

## Architecture

```
Client (Kelivo) → HTTP :8939 → Local MCP Server → Direct HTTP fetch
                                (no API key, no cloud dependency)
```

## Core Tools

Five tools matching Firecrawl's surface:

| Tool | Description |
|------|-------------|
| `firecrawl_scrape` | Fetch URL, return Markdown content |
| `firecrawl_search` | Web search via Google/Bing HTML |
| `firecrawl_map` | Extract all links from a page |
| `firecrawl_extract` | Get title + body + links in one call |
| `firecrawl_parse` | Parse raw HTML to clean text |

## Key Implementation

### HTML to Markdown

```python
from bs4 import BeautifulSoup
import markdownify

soup = BeautifulSoup(html, "html.parser")
for t in soup(["script","style","nav","footer","header","aside","noscript"]):
    t.decompose()
text = markdownify.markdownify(str(soup), heading_style="ATX")
```

Fallback when deps missing: `re.sub(r'<[^>]+>', ' ', html)`.

### Search Engine Scraping

Google HTML scraping — fragile, falls back to Bing:

```python
def web_search(query, count=5):
    url = f"https://www.google.com/search?q={quote(query)}&num={count}"
    html, _ = fetch(url)
    links = re.findall(r'<a[^>]*href="/url\?q=(https?://[^"&]+)[^"]*"[^>]*>(.*?)</a>', html)
    if not links:  # Google blocked — try Bing
        url = f"https://www.bing.com/search?q={quote(query)}&count={count}"
        html, _ = fetch(url)
        links = re.findall(r'<a[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', html)
    return [{"title": clean(title), "url": unquote(href)} for href, title in links[:count]]
```

Search engines frequently block automated requests. arXiv search (`http://export.arxiv.org/api/query`) is more reliable for academic content.

### Serving

ThreadingTCPServer on port 8939, handles both `/` and `/mcp` paths. Same HTTP handler pattern as all other MCP servers in this suite.

## Kelivo Config

```json
{
  "name": "firecrawl-local",
  "type": "streamableHttp",
  "baseUrl": "http://192.168.1.88:8939"
}
```

## Dependencies

```bash
python3 -m pip install beautifulsoup4 markdownify
```

Both are optional — the server degrades gracefully to regex-based extraction.
