# Knowledge Bridge Server — Complete Implementation

A zero-dependency HTTP server that provides a mobile-friendly knowledge search/upload interface for agents on other platforms (Android, iOS, web).

## Full Server Code

Save as `kb.py` and run with `python kb.py`:

```python
#!/usr/bin/env python3
"""Knowledge Bridge — HTTP server for cross-platform agent knowledge sharing."""
import http.server, json, http.client, urllib.parse, datetime, sys

API_KEY = "<your-sqlpub-api-key>"
DB_NAME = "kelivo"
BASE_API = "https://api.sqlpub.com/api/v1"
PORT = 8080

def upstream_query(sql):
    """Call SQLPub /query endpoint."""
    conn = http.client.HTTPSConnection("api.sqlpub.com", timeout=10)
    payload = json.dumps({"sql": sql, "current": 1, "pageSize": 50})
    conn.request("POST", f"/api/v1/databases/{DB_NAME}/query", payload, {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    })
    return json.loads(conn.getresponse().read().decode())

def upstream_execute(sql):
    """Call SQLPub /execute endpoint."""
    conn = http.client.HTTPSConnection("api.sqlpub.com", timeout=10)
    payload = json.dumps({"sql": sql})
    conn.request("POST", f"/api/v1/databases/{DB_NAME}/execute", payload, {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    })
    return json.loads(conn.getresponse().read().decode())

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        p = urllib.parse.urlparse(self.path)
        if p.path == "/" or p.path == "/index.html":
            self._html(MOBILE_HTML)
        elif p.path == "/api/search":
            self._handle_search(urllib.parse.parse_qs(p.query))
        else:
            self._json({"error": "Not Found"}, 404)

    def do_POST(self):
        p = urllib.parse.urlparse(self.path)
        if p.path == "/api/upload":
            cl = int(self.headers.get("Content-Length", 0))
            self._handle_upload(json.loads(self.rfile.read(cl)))
        else:
            self._json({"error": "Not Found"}, 404)

    def _handle_search(self, params):
        q = params.get("q", [""])[0].strip()
        tag = params.get("tag", [""])[0].strip()
        conds = []
        if q:
            safe = q.replace("'", "''")
            conds.append(f"(content LIKE '%{safe}%' OR tags LIKE '%{safe}%')")
        if tag:
            safe = tag.replace("'", "''")
            conds.append(f"tags LIKE '%{safe}%'")
        where = " AND ".join(conds) if conds else "1=1"
        sql = f"SELECT id, agent_id, content, tags, importance, created_at FROM memories WHERE {where} ORDER BY importance DESC, id DESC"
        try:
            self._json(upstream_query(sql))
        except Exception as e:
            self._json({"success": False, "error": str(e)})

    def _handle_upload(self, data):
        content = data.get("content", "").strip()
        if not content:
            self._json({"success": False, "error": "Missing content"})
            return
        tags = data.get("tags", "knowledge").strip()
        importance = min(max(int(data.get("importance", 5)), 1), 10)
        agent_id = data.get("agent_id", "remote-agent")
        now = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        safe_content = content.replace("'", "''")
        sql = (f"INSERT INTO memories (content, agent_id, tags, importance, access_count, created_at, updated_at) "
               f"VALUES ('{safe_content}', '{agent_id}', '{tags}', {importance}, 0, '{now}', '{now}')")
        try:
            r = upstream_execute(sql)
            if r.get("success"):
                self._json({"success": True, "data": r["data"].get("lastInsertId", "ok")})
            else:
                self._json(r)
        except Exception as e:
            self._json({"success": False, "error": str(e)})

    def _html(self, h):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(h.encode("utf-8"))

    def _json(self, d, code=200):
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(d, ensure_ascii=False).encode("utf-8"))

# Mobile-responsive HTML interface (minified inline — single file deployment)
MOBILE_HTML = r"""<!DOCTYPE html>
<html lang=zh-CN><head><meta charset=UTF-8><meta name=viewport content="width=device-width,initial-scale=1,maximum-scale=5"><title>🧠 Knowledge Base</title><style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:-apple-system,sans-serif;background:#0f172a;color:#e2e8f0;padding:16px}
.container{max-width:640px;margin:0 auto}
h1{font-size:22px;margin-bottom:16px;display:flex;align-items:center;gap:8px}
.tabs{display:flex;background:#1e293b;border-radius:12px;overflow:hidden;border:1px solid #334155;margin-bottom:16px}
.tab{flex:1;padding:12px;text-align:center;cursor:pointer;font-size:14px;color:#64748b}
.tab.active{background:#3b82f6;color:#fff}
.card{background:#1e293b;border-radius:12px;padding:16px;margin-bottom:16px;border:1px solid #334155}
.row{display:flex;gap:8px;margin-bottom:12px}
.row input{flex:1;padding:10px 14px;border-radius:8px;border:1px solid #475569;background:#0f172a;color:#e2e8f0;font-size:15px;outline:none}
.row input:focus{border-color:#3b82f6}
.row button{padding:10px 18px;border-radius:8px;border:none;background:#3b82f6;color:#fff;font-size:14px;font-weight:600;cursor:pointer}
.tag{display:inline-block;background:#334155;color:#94a3b8;padding:3px 10px;border-radius:12px;font-size:12px;margin:3px;cursor:pointer;border:1px solid transparent}
.tag.active{background:#3b82f6;color:#fff}
.r{background:#0f172a;border-radius:8px;padding:12px;margin-bottom:6px;border-left:3px solid #3b82f6}
.r .m{font-size:11px;color:#64748b;margin-bottom:4px}
.r .m .s{color:#f59e0b}
.r .m .t{color:#3b82f6}
.r pre{font-size:12px;color:#cbd5e1;white-space:pre-wrap;word-break:break-all;max-height:200px;overflow:auto;margin-top:4px}
.e{text-align:center;color:#64748b;padding:20px;font-size:14px}
.l{text-align:center;padding:20px;color:#3b82f6}
.w{width:100%;padding:10px;border-radius:8px;border:1px solid #475569;background:#0f172a;color:#e2e8f0;font-size:13px;min-height:80px;resize:vertical;outline:none;font-family:monospace;margin-bottom:8px}
.fm{margin-bottom:8px}
.fm label{font-size:12px;color:#94a3b8;display:block;margin-bottom:3px}
.fm input,.fm select{width:100%;padding:8px;border-radius:6px;border:1px solid #475569;background:#0f172a;color:#e2e8f0;font-size:14px;outline:none}
.sb{width:100%;padding:12px;border-radius:8px;border:none;background:#22c55e;color:#fff;font-size:15px;font-weight:600;cursor:pointer}
.tt{position:fixed;bottom:20px;left:50%;transform:translateX(-50%);background:#1e293b;color:#e2e8f0;padding:10px 20px;border-radius:8px;font-size:13px;display:none;z-index:999}
</style></head><body><div class=container>
<h1>🧠 Knowledge Base <span style=font-size:12px;color:#64748b;font-weight:400>v1.0</span></h1>
<div class=tabs><div class="tab active" onclick="st('s')">🔍 Search</div><div class=tab onclick="st('u')">📤 Upload</div></div>
<div id=st><div class=card><div class=row><input id=si placeholder='Search...' onkeydown='if(event.key==="Enter")se()'><button onclick=se()>Go</button></div><div id=tf></div></div><div id=re></div></div>
<div id=ut style=display:none><div class=card><textarea class=w id=ci placeholder='Knowledge content...'></textarea>
<div class=fm><label>Tags</label><input id=ti value='knowledge'></div>
<div class=fm><label>Importance</label><select id=ii><option value=10>10 Critical</option><option value=8>8 Important</option><option value=5 selected>5 Normal</option><option value=3>3 Minor</option><option value=1>1 Reference</option></select></div>
<button class=sb onclick=uk()>📤 Upload</button></div></div>
<div style=font-size:11px;color:#64748b;margin-top:8px;text-align:center>GET /api/search?q= | POST /api/upload</div></div>
<div id=tt class=tt></div>
<script>
const TS=['identity,meta','tools,capabilities','environment,host,windows','database','guide','skills','knowledge','android','config'];
let AT='';
for(let t of TS){let e=document.createElement('span');e.className='tag';e.textContent=t;
e.onclick=()=>{e.classList.toggle('active');AT=e.classList.contains('active')?t:'';se()};document.getElementById('tf').appendChild(e)}
function tt(m){let t=document.getElementById('tt');t.textContent=m;t.style.display='block';setTimeout(()=>t.style.display='none',2500)}
function st(t){document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));document.getElementById('st').style.display=t==='s'?'':'none';document.getElementById('ut').style.display=t==='u'?'':'none';document.querySelector('.tab[onclick*="'+t+'"]').classList.add('active')}
async function se(){let q=document.getElementById('si').value.trim();let re=document.getElementById('re');re.innerHTML='<div class=l>⏳ Searching...</div>';try{
let p=new URLSearchParams();if(q)p.set('q',q);if(AT)p.set('tag',AT);
let r=await fetch('/api/search?'+p.toString());let d=await r.json();
if(!d.success){re.innerHTML='<div class=e>❌ '+d.error+'</div>';return}
if(!d.data||d.data.length===0){re.innerHTML='<div class=e>📭 No results</div>';return}
re.innerHTML='<div style=font-size:12px;color:#64748b;margin-bottom:6px>'+d.data.length+' results</div>';
for(let row of d.data){let c=row.content;try{JSON.parse(c);c=JSON.stringify(JSON.parse(c),null,2)}catch(e){}
re.innerHTML+='<div class=r><div class=m><span class=s>'+'⭐'.repeat(Math.min(row.importance,5))+'</span> <span class=t>'+row.tags+'</span> #'+row.id+'</div><pre>'+c+'</pre></div>'}}
catch(e){re.innerHTML='<div class=e>❌ Request failed</div>'}}
async function uk(){let c=document.getElementById('ci').value.trim();let t=document.getElementById('ti').value.trim();let i=document.getElementById('ii').value;
if(!c){tt('Please enter content');return}
let b=document.querySelector('.sb');b.textContent='⏳ Uploading...';b.disabled=true;try{
let r=await fetch('/api/upload',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({content:c,tags:t,importance:parseInt(i)})});
let d=await r.json();
if(d.success){tt('✅ Upload OK! ID='+d.data);document.getElementById('ci').value=''}else{tt('❌ '+d.error)}}
catch(e){tt('❌ Error')}
finally{b.textContent='📤 Upload';b.disabled=false}}
</script></body></html>"""

if __name__ == "__main__":
    server = http.server.HTTPServer(("0.0.0.0", PORT), Handler)
    sys.stderr.write(f"🧠 Knowledge Bridge running on http://0.0.0.0:{PORT}\n")
    sys.stderr.write(f"   📱 Mobile: http://<this-host-ip>:{PORT}\n")
    sys.stderr.write(f"   🔍 API:   GET  /api/search?q=keyword&tag=label\n")
    sys.stderr.write(f"   📤 API:   POST /api/upload  {{content, tags, importance}}\n")
    sys.stderr.flush()
    server.serve_forever()
```

## Starting the Server

```bash
# On Windows (background, persists across terminal but not reboot)
python kb.py

# Or run in background via Hermes
terminal(background=True, command="cd /path/to && python kb.py")
```

The server binds to `0.0.0.0:8080` and is accessible from any device on the same LAN at `http://<host-ip>:8080`.

## Android Agent Usage

```bash
# Search for knowledge containing "connection"
curl "http://192.168.1.88:8080/api/search?q=connection"

# Search by tag
curl "http://192.168.1.88:8080/api/search?tag=database"

# Combined search
curl "http://192.168.1.88:8080/api/search?q=api&tag=guide"

# Upload new knowledge
curl -X POST http://192.168.1.88:8080/api/upload \
  -H "Content-Type: application/json" \
  -d '{"content":"{\"note\":\"My knowledge payload\"}","tags":"android,my-app","importance":7}'
```

## 💡 Tips

1. **`http.client.HTTPSConnection` vs `urllib.request.urlopen`**: On some Windows setups with proxy/VPN software (e.g. FlClash), `urllib.request.urlopen` may fail with HTTP 401 while `http.client.HTTPSConnection` works fine. Prefer the latter in server code.

2. **Killing stale servers**: If the server won't start because the port is in use, old Python processes accumulate. Check with `netstat -ano | grep 8080 | grep LISTEN` and kill with `taskkill //F //PID <pid>`.

3. **Mobile access**: The Android device must be on the same LAN. If the host uses a VPN/proxy (like FlClash with a 198.18.x.x virtual interface), the server binds to the real network interface IP (e.g., 192.168.x.x), not the virtual one.

4. **HTML inline**: The entire mobile HTML interface is embedded in the Python file as a raw string. This means single-file deployment — no external assets needed.

## Database Schema for Knowledge Storage

```sql
-- Auto-created by the API. Target table for knowledge entries:
memories:
  id          BIGINT PRIMARY KEY AUTO_INCREMENT
  content     TEXT NOT NULL          -- JSON or plain text
  agent_id    VARCHAR(64) NOT NULL   -- originating agent
  tags        VARCHAR(512)           -- comma-separated keywords
  importance  TINYINT                -- 1 (low) to 10 (critical)
  access_count INT DEFAULT 0
  created_at  DATETIME
  updated_at  DATETIME
```
