# SQLPub REST API Reference

Base URL: `https://api.sqlpub.com/api/v1`
Auth Header: `Authorization: Bearer <api_key>`
Content-Type: `application/json`

## Endpoints

### Query (SELECT only)
```
POST /databases/{database_name}/query
```

**Required body parameters:**
```json
{
  "sql": "SELECT * FROM table_name",
  "current": 1,
  "pageSize": 10
}
```

⚠️ `current` and `pageSize` are **mandatory** — omitting them returns `{"errorCode": 1, "errorMessage": "params invalid"}`.

**Success response:**
```json
{
  "success": true,
  "errorCode": 0,
  "errorMessage": "",
  "data": [
    { "col1": "val1", "col2": "val2" }
  ]
}
```

### Execute (INSERT/UPDATE/DELETE)
```
POST /databases/{database_name}/execute
```

**Body:**
```json
{
  "sql": "INSERT INTO table (col) VALUES ('val')"
}
```

**Success response:**
```json
{
  "success": true,
  "errorCode": 0,
  "errorMessage": "",
  "data": {
    "lastInsertId": 1,
    "rowsAffected": 1
  }
}
```

## Database Name

The `{database_name}` is the **MySQL schema name** displayed in the SQLPub console (e.g., `kelivo`). It is NOT:
- The internal numeric instance ID (e.g., `41578`) — this returns `"get user conn failed"`
- The connection username

## Python Example

```python
import urllib.request
import json

KEY = "<api_key>"
BASE = "https://api.sqlpub.com/api/v1"

def query(sql, db="kelivo"):
    url = f"{BASE}/databases/{db}/query"
    payload = {"sql": sql, "current": 1, "pageSize": 50}
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST')
    req.add_header('Authorization', f'Bearer {KEY}')
    req.add_header('Content-Type', 'application/json')
    resp = urllib.request.urlopen(req, timeout=10)
    return json.loads(resp.read().decode('utf-8'))

def execute(sql, db="kelivo"):
    url = f"{BASE}/databases/{db}/execute"
    payload = {"sql": sql}
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST')
    req.add_header('Authorization', f'Bearer {KEY}')
    req.add_header('Content-Type', 'application/json')
    resp = urllib.request.urlopen(req, timeout=10)
    return json.loads(resp.read().decode('utf-8'))

# Usage
result = query("SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA='kelivo'")
for row in result['data']:
    print(row['TABLE_NAME'])

result = execute("INSERT INTO sessions (session_id, agent_id, summary, created_at, updated_at) VALUES ('test-001', 'hermes', 'test', NOW(), NOW())")
print(f"Inserted: {result['data']['lastInsertId']}")
```

## Console Access

| URL | Purpose |
|-----|---------|
| https://console.sqlpub.com | Login & dashboard |
| https://console.sqlpub.com/dashboard/overview | Dashboard overview |
| https://console.sqlpub.com/dashboard/userDb | Shared instance list |
| https://console.sqlpub.com/dashboard/userDb/detail/{id} | Instance detail page |
| https://console.sqlpub.com/account/apikey | API key management |
| https://sqlpub.com/docs/api | Official API docs |
| https://client.sqlpub.com | Web SQL client |

## Troubleshooting

| Error | Cause | Fix |
|-------|-------|-----|
| `params invalid` | Missing `current`/`pageSize` in query body | Add pagination params |
| `get user conn failed` | Wrong database name or instance not found | Use the correct schema name (not numeric ID) |
| `Error 1064` | SQL syntax error — SHOW/DDL not supported | Use SELECT only for `/query` endpoint |
