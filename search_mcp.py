#!/usr/bin/env python3
"""
Search & Knowledge MCP — arXiv论文搜索、网页内容获取、搜索分析
Port 8936
"""
import json,os,sys,time,re,logging,socketserver,urllib.request,urllib.parse
_clean=[p for p in sys.path if 'hermes-agent' not in p and 'venv' not in p]
if len(_clean)<len(sys.path): sys.path=_clean; sys.path_importer_cache.clear()
from http.server import BaseHTTPRequestHandler
from pathlib import Path

PORT=8936
LOG_FILE=Path("/var/log/mcp/search-mcp.log") if os.name!="nt" else Path.home()/"AppData/Local/hermes/logs/search-mcp.log"
LOG_FILE.parent.mkdir(parents=True,exist_ok=True)
logging.basicConfig(level=logging.INFO,format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(str(LOG_FILE),encoding="utf-8"),logging.StreamHandler(sys.stderr)])
logger=logging.getLogger("search-mcp")
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

def fetch_url(url,timeout=15):
    req=urllib.request.Request(url,headers={"User-Agent":UA})
    with urllib.request.urlopen(req,timeout=timeout) as r:
        return r.read().decode('utf-8',errors='replace')

def arxiv_search(query,max_results=8):
    """Search arXiv papers via official API."""
    params=urllib.parse.urlencode({"search_query":f"all:{query}","start":0,"max_results":max_results,"sortBy":"relevance","sortOrder":"descending"})
    results=[]
    try:
        xml=fetch_url(f"http://export.arxiv.org/api/query?{params}",20)
        entries=re.findall(r'<entry>(.*?)</entry>',xml,re.DOTALL)
        for entry in entries:
            t=re.search(r'<title>(.*?)</title>',entry,re.DOTALL)
            s=re.search(r'<summary>(.*?)</summary>',entry,re.DOTALL)
            l=re.search(r'<id>(.*?)</id>',entry)
            p=re.search(r'<published>(.*?)</published>',entry)
            a=re.findall(r'<name>(.*?)</name>',entry)
            results.append({
                "title":t.group(1).strip().replace('\n',' ') if t else '',
                "url":l.group(1) if l else '','summary':s.group(1).strip().replace('\n',' ')[:300] if s else '',
                "published":p.group(1)[:10] if p else "","authors":a[:5]
            })
    except Exception as e: logger.error(f"arXiv error: {e}")
    return results

TOOLS=[
    {"name":"arxiv_search","description":"搜索arXiv学术论文（人机交互/情感/机器人等任何主题）","inputSchema":{"type":"object","properties":{"query":{"type":"string"},"max_results":{"type":"number","default":8}},"required":["query"]}},
    {"name":"fetch_arxiv_paper","description":"通过arXiv ID或URL获取论文摘要","inputSchema":{"type":"object","properties":{"arxiv_id":{"type":"string"}},"required":["arxiv_id"]}},
    {"name":"web_search","description":"搜索互联网（注意：搜索引擎可能限制自动请求，arXiv搜索更稳定）","inputSchema":{"type":"object","properties":{"query":{"type":"string"},"max_results":{"type":"number","default":5}},"required":["query"]}},
    {"name":"search_and_fetch","description":"搜索并获取第一个结果的页面内容","inputSchema":{"type":"object","properties":{"query":{"type":"string"}},"required":["query"]}},
]

def exec_tool(name,args):
    if name=="arxiv_search":
        r=arxiv_search(args.get("query",""),int(args.get("max_results",8)))
        return json.dumps({"query":args.get("query",""),"results":r,"total":len(r)},ensure_ascii=False)
    if name=="fetch_arxiv_paper":
        aid=args.get("arxiv_id","")
        if not aid.startswith("http"): aid=f"https://arxiv.org/abs/{aid}"
        try:
            html=fetch_url(aid,15)
            t=re.search(r'<h1 class="title.*?">(.*?)</h1>',html,re.DOTALL)
            ab=re.search(r'<blockquote class="abstract.*?">(.*?)</blockquote>',html,re.DOTALL)
            au=re.search(r'<div class="authors".*?>(.*?)</div>',html,re.DOTALL)
            return json.dumps({"id":args.get("arxiv_id",""),
                "title":re.sub(r'<[^>]+>','',t.group(1)).strip() if t else "",
                "abstract":re.sub(r'<[^>]+>','',ab.group(1)).strip()[:500] if ab else "",
                "authors":re.sub(r'<[^>]+>','',au.group(1)).strip() if au else ""},ensure_ascii=False)
        except Exception as e: return json.dumps({"error":str(e)},ensure_ascii=False)
    if name=="web_search":
        try:
            from googlesearch import search as _gs
            results=[{"title":"","url":u,"snippet":""} for u in _gs(args.get("query",""),num_results=int(args.get("max_results",5)),lang="zh-CN")]
            return json.dumps({"query":args.get("query",""),"results":results,"total":len(results)},ensure_ascii=False)
        except Exception as e: return json.dumps({"query":args.get("query",""),"results":[],"error":str(e),"_note":"搜索引擎反爬限制，arXiv搜索更可靠"},ensure_ascii=False)
    if name=="search_and_fetch":
        try:
            from googlesearch import search as _gs
            urls=list(_gs(args.get("query",""),num_results=3,lang="zh-CN"))
            if not urls: return json.dumps({"error":"No results"})
            html=fetch_url(urls[0],15)
            text=re.sub(r'<[^>]+>',' ',html)
            lines=[l.strip() for l in text.split('\n') if l.strip()]
            return json.dumps({"url":urls[0],"content":'\n'.join(lines)[:10000]},ensure_ascii=False)
        except Exception as e: return json.dumps({"error":str(e)},ensure_ascii=False)
    return None

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body=self.rfile.read(int(self.headers.get("Content-Length",0)))
        try: req=json.loads(body.decode("utf-8"))
        except: self._send(400,{"error":"Invalid JSON"}); return
        m=req.get("method",""); rid=req.get("id")
        if m=="initialize": self._send(200,{"jsonrpc":"2.0","id":rid,"result":{"protocolVersion":"2024-11-05","capabilities":{"tools":{"listChanged":False}},"serverInfo":{"name":"Search MCP","version":"1.0.0"}}})
        elif m=="notifications/initialized": self._send(200,{"jsonrpc":"2.0"})
        elif m=="tools/list": self._send(200,{"jsonrpc":"2.0","id":rid,"result":{"tools":TOOLS}})
        elif m=="tools/call":
            p=req.get("params",{}); r=exec_tool(p.get("name",""),p.get("arguments",{}))
            if r: self._send(200,{"jsonrpc":"2.0","id":rid,"result":{"content":[{"type":"text","text":r}]}})
            else: self._send(200,{"jsonrpc":"2.0","id":rid,"error":{"code":-32602,"message":"Unknown tool"}})
        else: self._send(200,{"jsonrpc":"2.0","id":rid,"error":{"code":-32601,"message":f"Unknown: {m}"}})
    def do_GET(self): self._send(200,{"status":"ok","pid":os.getpid(),"service":"Search MCP","tools":len(TOOLS)})
    def do_OPTIONS(self):
        self.send_response(204);self.send_header("Access-Control-Allow-Origin","*");self.send_header("Access-Control-Allow-Methods","GET,POST,OPTIONS");self.send_header("Access-Control-Allow-Headers","Content-Type");self.end_headers()
    def _send(self,s,d):
        b=json.dumps(d,ensure_ascii=False).encode("utf-8")
        self.send_response(s);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(b)));self.send_header("Access-Control-Allow-Origin","*");self.end_headers();self.wfile.write(b)
    def log_message(self,*a): pass
    def log_request(self,*a): pass

class TS(socketserver.ThreadingTCPServer):
    allow_reuse_address=True;allow_reuse_port=True;daemon_threads=True

def main():
    try: import ctypes;ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x00000080)
    except: pass
    server=TS(("0.0.0.0",PORT),Handler)
    print(f"\nSearch MCP on :{PORT} — 4 tools (arxiv_search reliable, web_search experimental)",flush=True)
    logger.info("Started")
    try: server.serve_forever()
    except KeyboardInterrupt: server.shutdown()
if __name__=="__main__": main()
