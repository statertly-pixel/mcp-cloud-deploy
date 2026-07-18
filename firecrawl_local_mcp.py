#!/usr/bin/env python3
"""
Firecrawl 本地 MCP — 完全本地运行的网页抓取/搜索/分析
无需 API key，无需网络依赖
Port 8939
"""
import json, os, sys, time, re, logging, socketserver, urllib.request
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, urljoin

PORT = 8939
LOG_FILE = Path("/var/log/mcp/firecrawl-mcp.log") if os.name!="nt" else Path.home() / "AppData/Local/hermes/logs/firecrawl-mcp.log"
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(str(LOG_FILE), encoding="utf-8"), logging.StreamHandler(sys.stderr)])
logger = logging.getLogger("firecrawl-mcp")

HAVE_BS4 = False; HAVE_MD = False
try: from bs4 import BeautifulSoup; HAVE_BS4 = True
except: pass
try: import markdownify; HAVE_MD = True
except: pass

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="replace"), r.status

def html_to_markdown(html, url=""):
    if HAVE_BS4:
        soup = BeautifulSoup(html, "html.parser")
        for t in soup(["script","style","nav","footer","header","aside","noscript","iframe"]): t.decompose()
        if HAVE_MD:
            text = str(soup)
            import markdownify
            text = markdownify.markdownify(text, heading_style="ATX", strip=["img","hr"])
        else:
            text = soup.get_text(separator="\n")
    else:
        text = re.sub(r'<[^>]+>', ' ', html)
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    return "\n".join(lines)[:50000]

def extract_title(html):
    m = re.search(r'<title>(.*?)</title>', html, re.DOTALL)
    return m.group(1).strip() if m else ""

def extract_links(html, base_url):
    links = []
    if HAVE_BS4:
        soup = BeautifulSoup(html, "html.parser")
        for a in soup.find_all("a", href=True):
            h = a["href"]
            if h.startswith("/"): h = urljoin(base_url, h)
            if h.startswith(("http://","https://")):
                links.append({"url": h, "text": a.get_text(strip=True)[:80]})
    return links[:100]

# 搜索引擎（兼容 Firecrawl search）
SEARCH_ENGINES = {
    "google": "https://www.google.com/search?q={q}&num={n}",
    "bing": "https://www.bing.com/search?q={q}&count={n}",
}

def web_search(query, count=5):
    """Simple web search via Google HTML scraping"""
    results = []
    try:
        url = SEARCH_ENGINES["google"].format(q=urllib.parse.quote(query), n=count)
        html, status = fetch(url, 15)
        # Try Google result links
        links = re.findall(r'<a[^>]*href="/url\?q=(https?://[^"&]+)[^"]*"[^>]*>(.*?)</a>', html, re.DOTALL)
        for href, title in links[:count]:
            title = re.sub(r'<[^>]+>', '', title).strip()
            results.append({"title": title, "url": urllib.parse.unquote(href)})
        if not results:
            # Fallback: Bing
            url2 = SEARCH_ENGINES["bing"].format(q=urllib.parse.quote(query), n=count)
            html2, _ = fetch(url2, 15)
            links2 = re.findall(r'<a[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', html2, re.DOTALL)
            for href, title in links2[:count]:
                title = re.sub(r'<[^>]+>', '', title).strip()
                if title and not href.startswith("https://www.bing"):
                    results.append({"title": title, "url": href})
    except Exception as e:
        logger.error(f"Search error: {e}")
    return results

TOOLS = [
    {"name":"firecrawl_scrape","description":"抓取网页URL，返回Markdown格式内容","inputSchema":{"type":"object","properties":{"url":{"type":"string"}},"required":["url"]}},
    {"name":"firecrawl_search","description":"搜索网页并返回结果列表","inputSchema":{"type":"object","properties":{"query":{"type":"string"},"count":{"type":"number","default":5}},"required":["query"]}},
    {"name":"firecrawl_map","description":"提取网页中的所有链接","inputSchema":{"type":"object","properties":{"url":{"type":"string"}},"required":["url"]}},
    {"name":"firecrawl_extract","description":"从URL提取结构化信息（标题+正文+链接）","inputSchema":{"type":"object","properties":{"url":{"type":"string"}},"required":["url"]}},
    {"name":"firecrawl_parse","description":"解析HTML内容为纯文本/Markdown","inputSchema":{"type":"object","properties":{"html":{"type":"string"},"url":{"type":"string","default":""}}}},
]

def exec_tool(name, args):
    if name == "firecrawl_scrape":
        url = args.get("url", "")
        try:
            html, status = fetch(url)
            md = html_to_markdown(html, url)
            title = extract_title(html)
            return json.dumps({"success": True, "url": url, "status": status, "title": title, "content": md[:30000], "content_length": len(md)}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"success": False, "url": url, "error": str(e)}, ensure_ascii=False)
    if name == "firecrawl_search":
        results = web_search(args.get("query", ""), int(args.get("count", 5)))
        return json.dumps({"success": True, "query": args.get("query", ""), "results": results, "total": len(results)}, ensure_ascii=False)
    if name == "firecrawl_map":
        url = args.get("url", "")
        try:
            html, status = fetch(url)
            links = extract_links(html, url)
            return json.dumps({"success": True, "url": url, "links": links, "total": len(links)}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"success": False, "url": url, "error": str(e)}, ensure_ascii=False)
    if name == "firecrawl_extract":
        url = args.get("url", "")
        try:
            html, status = fetch(url)
            title = extract_title(html)
            md = html_to_markdown(html, url)
            links = extract_links(html, url)
            return json.dumps({"success": True, "url": url, "title": title, "content": md[:20000], "links_count": len(links), "links": links[:20]}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"success": False, "url": url, "error": str(e)}, ensure_ascii=False)
    if name == "firecrawl_parse":
        html = args.get("html", "")
        md = html_to_markdown(html, args.get("url", ""))
        title = extract_title(html)
        return json.dumps({"title": title, "content": md[:30000], "content_length": len(md)}, ensure_ascii=False)
    return None

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        try: req = json.loads(body.decode("utf-8"))
        except: self._json(400, {"error": "Invalid JSON"}); return
        m, rid = req.get("method", ""), req.get("id")
        if m == "initialize":
            self._json(200, {"jsonrpc":"2.0","id":rid,"result":{"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"Firecrawl Local MCP","version":"1.0.0","description":"Fully local, no API key needed"}}})
        elif m == "notifications/initialized": self._json(200, {"jsonrpc":"2.0"})
        elif m == "tools/list": self._json(200, {"jsonrpc":"2.0","id":rid,"result":{"tools":TOOLS}})
        elif m == "tools/call":
            p = req.get("params", {}); r = exec_tool(p.get("name", ""), p.get("arguments", {}))
            if r: self._json(200, {"jsonrpc":"2.0","id":rid,"result":{"content":[{"type":"text","text":r}]}})
            else: self._json(200, {"jsonrpc":"2.0","id":rid,"error":{"code":-32602,"message":"Unknown tool"}})
        else: self._json(200, {"jsonrpc":"2.0","id":rid,"error":{"code":-32601,"message":f"Unknown: {m}"}})
    def do_GET(self):
        if "/health" in self.path: self._json(200, {"status":"ok","pid":os.getpid(),"service":"Firecrawl Local MCP","tools":len(TOOLS)})
        else: self._json(404, {"error":"Not Found"})
    def do_OPTIONS(self):
        self.send_response(204);self.send_header("Access-Control-Allow-Origin","*");self.send_header("Access-Control-Allow-Methods","GET,POST,OPTIONS");self.send_header("Access-Control-Allow-Headers","Content-Type");self.end_headers()
    def _json(self,s,d):
        b=json.dumps(d,ensure_ascii=False).encode("utf-8")
        self.send_response(s);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(b)));self.send_header("Access-Control-Allow-Origin","*");self.end_headers();self.wfile.write(b)
    def log_message(self,*a): pass
    def log_request(self,*a): pass

class TS(socketserver.ThreadingTCPServer):
    allow_reuse_address=True;allow_reuse_port=True;daemon_threads=True

def main():
    try: import ctypes;ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x00000080)
    except: pass
    server = TS(("0.0.0.0", PORT), Handler)
    import socket as _sock
    lan = "unknown"
    try: s=_sock.socket(_sock.AF_INET,_sock.SOCK_DGRAM); s.connect(("192.168.1.1",80)); lan=s.getsockname()[0]; s.close()
    except: pass
    print(f"\n{'='*50}\n  Firecrawl Local MCP on :{PORT}\n  5 tools — 完全本地, 无需API Key\n{'='*50}", flush=True)
    print(f"  Kelivo → baseUrl: http://{lan}:{PORT}, type: streamableHttp\n", flush=True)
    logger.info(f"Started on {PORT}")
    try: server.serve_forever()
    except KeyboardInterrupt: server.shutdown()
if __name__ == "__main__": main()
