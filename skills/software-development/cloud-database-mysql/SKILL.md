---
name: cloud-database-mysql
description: Cloud MySQL database connectivity — connection via Python (pymysql), DBeaver GUI setup on Windows, and cloud-platform REST API usage (SQLPub, etc.).
category: software-development
triggers:
  - 'connect to mysql database'
  - 'dbeaver setup'
  - 'sqlpub api'
  - 'cloud mysql connection'
  - '(mysql|maria).*(host|port|user|password|database)'
---

# Cloud MySQL Database Connectivity

Connecting to MySQL databases hosted on cloud platforms (SQLPub, etc.) — via Python, DBeaver GUI, and REST API.

## Connection Methods

### 1. Python (pymysql)

```python
import pymysql
conn = pymysql.connect(
    host='<host>',
    port=<port>,
    user='<user>',
    password='<password>',
    database='<database>',
    connect_timeout=10
)
with conn.cursor() as cur:
    cur.execute('SHOW TABLES')
    for t in cur.fetchall():
        print(t[0])
conn.close()
```

### 2. DBeaver GUI (Windows Portable)

1. Download ZIP from `https://dbeaver.io/files/dbeaver-ce-latest-windows-x86_64.zip`
2. Extract to any folder, run `dbeaver.exe` (no installation needed)
3. **First-run dialogs** to dismiss:
   - "Statistics collection" → click **Confirm** (or check "Do not share data" first)
   - "Create sample database" → click **No**
4. **Create MySQL connection:**
   - `Ctrl+Shift+N` or `Database → New Database Connection`
   - Select **MySQL** from the grid → Next
   - Fill in: Host, Port, Database, Username, Password
   - Click **Finish** (or Test Connection first)

### 3. Cloud Platform REST API (SQLPub)

Base URL: `https://api.sqlpub.com/api/v1`
Auth: `Authorization: Bearer <api_key>`

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/databases/{db_name}/query` | POST | SELECT / read queries |
| `/databases/{db_name}/execute` | POST | INSERT / UPDATE / DELETE |

## ⚠️ Critical Pitfalls

### SQLPub API: `current` and `pageSize` are REQUIRED

The query endpoint **requires** pagination parameters alongside `sql`. Without them, it returns `"params invalid"`:

```json
// ✅ WORKS
{"sql": "SELECT * FROM users", "current": 1, "pageSize": 10}

// ❌ FAILS with "params invalid"
{"sql": "SELECT * FROM users"}
```

### Database name in the API

The SQLPub API's `{db_name}` is the **MySQL schema/database name** (e.g., `kelivo`), NOT:
- The internal numeric ID from the console URL (e.g., `41578`)
- The account username

### DBeaver GUI: Tab navigation pitfalls

When filling fields via keyboard automation (type_text), ensure the input field has focus. Click directly on the input field before typing. Tab order in the MySQL connection settings page is:
Host → Port → Database → Username → Password

### 4. Agent Knowledge Persistence

This extends the `memories` table pattern — store compressed agent knowledge in a shared database so any agent instance can retrieve it.

**Schema (example):**
```sql
CREATE TABLE memories (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    content TEXT NOT NULL,
    agent_id VARCHAR(64) NOT NULL,
    tags VARCHAR(512),           -- comma-separated keywords
    importance TINYINT,          -- 1-10
    access_count INT DEFAULT 0,
    created_at DATETIME,
    updated_at DATETIME
);
```

**Store knowledge via SQLPub API:**
```python
def execute(sql):
    url = f"{BASE}/databases/{DB_NAME}/execute"
    payload = {"sql": sql}
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, method='POST')
    req.add_header('Authorization', f'Bearer {API_KEY}')
    req.add_header('Content-Type', 'application/json')
    resp = urllib.request.urlopen(req, timeout=10)
    return json.loads(resp.read().decode())

content_escaped = json.dumps(knowledge_dict).replace("'", "''")
sql = f"""INSERT INTO memories (content, agent_id, tags, importance, created_at, updated_at)
VALUES ('{content_escaped}', 'hermes-agent', 'identity,meta', 10, NOW(), NOW())"""
execute(sql)
```

**Retrieve by keyword or tag:**
```python
def query(sql):
    payload = {"sql": sql, "current": 1, "pageSize": 50}
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, method='POST')
    req.add_header('Authorization', f'Bearer {API_KEY}')
    req.add_header('Content-Type', 'application/json')
    resp = urllib.request.urlopen(req, timeout=10)
    return json.loads(resp.read().decode())

# By keyword
query("SELECT * FROM memories WHERE content LIKE '%agent%' OR tags LIKE '%agent%' ORDER BY importance DESC")
# By tag
query("SELECT * FROM memories WHERE tags LIKE '%database%' ORDER BY importance DESC")
# All, sorted by importance
query("SELECT * FROM memories ORDER BY importance DESC, id DESC")
```

**CRITICAL:** The SQLPub API's `query` endpoint **requires** `current` and `pageSize` in the body. Do NOT include `LIMIT` in your SQL — the API appends its own `LIMIT offset, count` based on these params.

### 5. Knowledge Bridge Server (Cross-Platform Agent Access)

When agents running on other platforms (Android, iOS, web) need to read/write the shared knowledge, create a lightweight HTTP server that proxies the SQLPub API. This keeps credentials server-side and provides a mobile-friendly interface.

**Architecture:**
```
[Android Agent] → HTTP → [Bridge Server] → SQLPub API → MySQL

Methods:
  GET  /api/search?q=keyword&tag=label  → search knowledge
  POST /api/upload                       → insert new knowledge
  GET  /                                 → mobile HTML interface
```

**Key implementation patterns:**

1. Use Python's built-in `http.server` — zero dependencies
2. Use `http.client.HTTPSConnection` for upstream API calls (NOT `urllib.request.urlopen`, which can have proxy issues on some Windows setups)
3. Bind to `0.0.0.0` so LAN clients can connect
4. Serve a mobile-responsive HTML page at `/` for manual browsing

**Server skeleton:**
```python
import http.server, json, http.client, urllib.parse, datetime

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        p = urllib.parse.urlparse(self.path)
        if p.path == "/":
            self._serve_html()          # return mobile HTML
        elif p.path == "/api/search":
            params = urllib.parse.parse_qs(p.query)
            q = params.get("q", [""])[0]
            tag = params.get("tag", [""])[0]
            # Build SQL, call upstream, return JSON

    def do_POST(self):
        if self.path == "/api/upload":
            # Read JSON body, validate, insert via upstream API

    def _upstream_query(self, sql):
        conn = http.client.HTTPSConnection("api.sqlpub.com", timeout=10)
        payload = json.dumps({"sql": sql, "current": 1, "pageSize": 50})
        conn.request("POST", f"/api/v1/databases/{DB_NAME}/query", payload, {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        })
        return json.loads(conn.getresponse().read())

http.server.HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
```

**Android Agent usage:**
```bash
# Search
curl "http://192.168.1.88:8080/api/search?q=connection"

# Upload
curl -X POST http://192.168.1.88:8080/api/upload \
  -H "Content-Type: application/json" \
  -d '{"content":"{...}","tags":"android,demo","importance":7}'
```

### 6. Weekly Cron Maintenance (Snapshot + Cleanup)

Schedule a weekly cron job that compresses user profile + agent memory into a structured snapshot and cleans up stale data.

**Cron schedule:** `0 9 * * 1` (every Monday 09:00)

**Prompt pattern (self-contained — includes API key and SQL inline):**

The cron prompt should instruct the agent to:
1. Read `memory` (user profile + agent memory)
2. Query knowledge base stats via bridge server or direct API
3. Search recent important sessions via `session_search`
4. **Cleanup stale entries** before creating new snapshot:
   ```sql
   -- Remove test data: importance≤5, tags like '%test%', older than 7 days
   DELETE FROM memories WHERE tags LIKE '%test%' AND importance <= 5 AND created_at < DATE_SUB(NOW(), INTERVAL 7 DAY)
   
   -- Keep only 3 most recent snapshots
   DELETE FROM memories WHERE tags LIKE 'snapshot%' AND id NOT IN (
     SELECT id FROM (SELECT id FROM memories WHERE tags LIKE 'snapshot%' ORDER BY id DESC LIMIT 3) AS keep
   )
   
   -- Remove low-value entries: importance≤3, older than 30 days
   DELETE FROM memories WHERE importance <= 3 AND created_at < DATE_SUB(NOW(), INTERVAL 30 DAY)
   ```
5. Upload compressed snapshot with tags `snapshot,weekly,<YYYY-MM>` and importance=9

**Verification:** After cleanup and upload, query to confirm:
```sql
SELECT id, tags, LEFT(content, 60) AS preview, importance, created_at FROM memories ORDER BY id DESC LIMIT 5
```

**Why cleanup matters:** Without periodic cleanup, test data, old snapshots, and low-value entries accumulate. The three-tier cleanup rules keep the knowledge base focused on high-quality, current entries.

### 7. SQLPub Console Navigation

To find database details and API keys:

1. Open `https://console.sqlpub.com` and log in
2. **Dashboard** → see resource overview (shared instances count, serverless count)
3. **共享实例 (Shared Instances)** → list view shows: database name, user, host:port, version, status
4. Click database name → **Detail page** at `/dashboard/userDb/detail/{id}` shows full connection info
5. **个人中心 (Profile) → 密钥管理 (API Keys)** at `/account/apikey` to create/manage API keys
6. The `{database_name}` in API endpoints is the **MySQL schema name** (e.g. `kelivo`), NOT the numeric ID from the URL

## References

See `references/sqlpub-api.md` for full API details and example transcripts.
See `references/knowledge-bridge.md` for a complete, runnable bridge server implementation and mobile HTML interface code.
