#!/usr/bin/env python3
"""
Web Fetch & Scrape MCP — HTTP请求、网页内容提取、数据抓取、文本分析
Port 8935
"""
import json, os, sys, time, re, logging, socketserver, urllib.request, urllib.parse
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from html.parser import HTMLParser

PORT=8935
LOG_FILE=Path("/var/log/mcp/web-mcp.log") if os.name!="nt" else Path.home()/"AppData/Local/hermes/logs/web-mcp.log"
LOG_FILE.parent.mkdir(parents=True,exist_ok=True)
logging.basicConfig(level=logging.INFO,format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(str(LOG_FILE),encoding="utf-8"),logging.StreamHandler(sys.stderr)])
logger=logging.getLogger("web-mcp")

try:
    from bs4 import BeautifulSoup
    HAVE_BS4=True
except: HAVE_BS4=False

# ─── HTML -> Text ─────────────────────────────────────────
def html_to_text(html, max_len=50000):
    if HAVE_BS4:
        soup=BeautifulSoup(html,'html.parser')
        for t in soup(['script','style','nav','footer','header','aside','noscript']): t.decompose()
        text=soup.get_text(separator='\n')
    else:
        text=re.sub(r'<[^>]+>',' ',html)
    lines=[l.strip() for l in text.split('\n') if l.strip()]
    text='\n'.join(lines)
    return text[:max_len]

def extract_links(html, base_url):
    links=[]; seen=set()
    if HAVE_BS4:
        soup=BeautifulSoup(html,'html.parser')
        for a in soup.find_all('a',href=True):
            h=a['href']
            if h.startswith('/'): h=urllib.parse.urljoin(base_url,h)
            if h not in seen and h.startswith(('http://','https://')):
                seen.add(h); links.append({"url":h,"text":a.get_text(strip=True)[:80]})
    return links[:50]

def get_page(url, timeout=15):
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"})
    with urllib.request.urlopen(req,timeout=timeout) as r:
        html=r.read().decode('utf-8',errors='replace')
    return html, r.status, dict(r.headers)

TOOLS=[
    {"name":"fetch_url","description":"获取网页HTML内容","inputSchema":{"type":"object","properties":{"url":{"type":"string"},"extract_text":{"type":"boolean","default":True}},"required":["url"]}},
    {"name":"extract_content","description":"从HTML提取正文文本（去导航/广告/脚本）","inputSchema":{"type":"object","properties":{"url":{"type":"string"}},"required":["url"]}},
    {"name":"extract_links","description":"提取页面中的所有链接","inputSchema":{"type":"object","properties":{"url":{"type":"string"}},"required":["url"]}},
    {"name":"analyze_text","description":"分析文本：字数统计、关键词提取、语言检测","inputSchema":{"type":"object","properties":{"text":{"type":"string"}},"required":["text"]}},
    {"name":"batch_fetch","description":"批量获取多个URL内容","inputSchema":{"type":"object","properties":{"urls":{"type":"array","items":{"type":"string"}},"max_pages":{"type":"number","default":5}},"required":["urls"]}},
]

def exec_tool(name,args):
    if name=="fetch_url":
        url=args["url"]; html,status,headers=get_page(url)
        text=html_to_text(html) if args.get("extract_text",True) else html
        return json.dumps({"url":url,"status":status,"content_length":len(html),"text":text[:10000],"headers":dict(headers)},ensure_ascii=False)
    if name=="extract_content":
        url=args["url"]; html,status,_=get_page(url)
        text=html_to_text(html)
        return json.dumps({"url":url,"title":re.search(r'<title>(.*?)</title>',html,re.DOTALL).group(1).strip() if re.search(r'<title>(.*?)</title>',html,re.DOTALL) else "","text":text[:20000]},ensure_ascii=False)
    if name=="extract_links":
        url=args["url"]; html,status,_=get_page(url)
        links=extract_links(html,url)
        return json.dumps({"url":url,"links":links,"count":len(links)},ensure_ascii=False)
    if name=="analyze_text":
        t=args.get("text","")
        words=len(t.split()); chars=len(t)
        # Simple keyword extraction (most frequent non-stop words)
        stopwords={"的","了","是","在","我","有","和","就","不","人","都","一","一个","上","也","很","到","说","要","去","你","会","着","没有","看","好","自己","这","他","她","它","们","那","些","什么","怎么","为什么","因为","所以","但是","如果","虽然","而且","或者","然后","可以","能","已经","还","又","被","把","让","从","对","与","为","向","以"}
        wc={}; import re as re2
        for w in re2.findall(r'[\u4e00-\u9fff\w]+',t.lower()):
            if w not in stopwords and len(w)>1: wc[w]=wc.get(w,0)+1
        top_keywords=sorted(wc.items(),key=lambda x:-x[1])[:20]
        return json.dumps({"chars":chars,"words":words,"lines":t.count('\n')+1,"top_keywords":[{"word":k,"count":v} for k,v in top_keywords]},ensure_ascii=False)
    if name=="batch_fetch":
        urls=args.get("urls",[])[:args.get("max_pages",5)]
        results=[]
        for u in urls:
            try: html,status,_=get_page(u); results.append({"url":u,"status":status,"text":html_to_text(html)[:5000]})
            except Exception as e: results.append({"url":u,"error":str(e)})
        return json.dumps({"fetched":len(results),"results":results},ensure_ascii=False)
    return None

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body=self.rfile.read(int(self.headers.get("Content-Length",0)))
        try: req=json.loads(body.decode("utf-8"))
        except: self._send(400,{"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Invalid JSON"}}); return
        m=req.get("method",""); rid=req.get("id")
        if m=="initialize":
            self._send(200,{"jsonrpc":"2.0","id":rid,"result":{"protocolVersion":"2024-11-05","capabilities":{"tools":{"listChanged":False}},"serverInfo":{"name":"Web Fetch MCP","version":"1.0.0"}}})
        elif m=="notifications/initialized": self._send(200,{"jsonrpc":"2.0"})
        elif m=="tools/list": self._send(200,{"jsonrpc":"2.0","id":rid,"result":{"tools":TOOLS}})
        elif m=="tools/call":
            p=req.get("params",{}); r=exec_tool(p.get("name",""),p.get("arguments",{}))
            if r: self._send(200,{"jsonrpc":"2.0","id":rid,"result":{"content":[{"type":"text","text":r}]}})
            else: self._send(200,{"jsonrpc":"2.0","id":rid,"error":{"code":-32602,"message":"Unknown tool"}})
        else: self._send(200,{"jsonrpc":"2.0","id":rid,"error":{"code":-32601,"message":f"Unknown: {m}"}})
    def do_GET(self): self._send(200,{"status":"ok","pid":os.getpid(),"service":"Web Fetch MCP","tools":len(TOOLS)})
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
    print(f"\nWeb Fetch MCP on :{PORT} — 5 tools (fetch/extract/links/analyze/batch)",flush=True)
    logger.info(f"Started on port {PORT}")
    try: server.serve_forever()
    except KeyboardInterrupt: server.shutdown()
if __name__=="__main__": main()
