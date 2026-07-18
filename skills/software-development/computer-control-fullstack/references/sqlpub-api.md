# SQLPub REST API Reference

SQLPub (`sqlpub.com`) 是一个中国 Serverless MySQL 云数据库平台，提供 REST API 用于查询和管理数据库。

## API 基础

| 项目 | 值 |
|------|-----|
| **Base URL** | `https://api.sqlpub.com/api/v1` |
| **认证方式** | `Authorization: Bearer <your_api_key>` |
| **Content-Type** | `application/json` |
| **API Key 管理** | 控制台 → 密钥管理 (`/account/apikey`) |

## 支持的端点

SQLPub API 目前只有两个端点：

### 执行查询 (SELECT)

```
POST /databases/{database_name}/query
```

Request body:
```json
{
  "sql": "SELECT * FROM users LIMIT 10"
}
```

### 执行写操作 (INSERT/UPDATE/DELETE)

```
POST /databases/{database_name}/execute
```

Request body:
```json
{
  "sql": "INSERT INTO users (name) VALUES (\"test\")"
}
```

## 数据库名称说明

> ⚠️ **重要:** `{database_name}` 是 **SQLPub 控制台中的实例名称**，不是 MySQL 内部的 schema/database 名。
>
> - 共享实例（免费版/开发版）在控制台创建一个"数据库实例"，每个实例有一个显示名称
> - MySQL 连接时的 `database` 参数（如 `kelivo`）是实例内部的 schema 名，**不等于** API 的 `database_name`
> - 正确的 `database_name` 在控制台的"共享实例"列表中查看

## 错误处理

| errorCode | errorMessage | 含义 |
|-----------|-------------|------|
| 1 | `params invalid` | `{database_name}` 不识别（不是有效实例名） |
| 1 | `get user conn failed, err: sql: no rows in result set` | 实例名正确但该实例没有对应连接记录 |
| - | HTTP 404 | 端点不存在或不受支持 |

## curl 示例

```bash
KEY="your_api_key_here"

# 查询
curl -X POST "https://api.sqlpub.com/api/v1/databases/my_db/query" \
  -H "Authorization: Bearer $KEY" \
  -H "Content-Type: application/json" \
  -d '{"sql": "SHOW TABLES"}'

# 写入
curl -X POST "https://api.sqlpub.com/api/v1/databases/my_db/execute" \
  -H "Authorization: Bearer $KEY" \
  -H "Content-Type: application/json" \
  -d '{"sql": "INSERT INTO users (name) VALUES (\"test\")"}'
```

## Python 示例

```python
import urllib.request, json

KEY = "your_api_key_here"
BASE = "https://api.sqlpub.com/api/v1"
DB = "your_database_name"

url = f"{BASE}/databases/{DB}/query"
data = json.dumps({"sql": "SELECT 1 AS test"}).encode('utf-8')
req = urllib.request.Request(url, data=data, method='POST')
req.add_header('Authorization', f'Bearer {KEY}')
req.add_header('Content-Type', 'application/json')

resp = urllib.request.urlopen(req, timeout=10)
result = json.loads(resp.read().decode('utf-8'))
print(result)
```

## 注意事项

- API Key 在控制台创建后需要妥善保管
- 可随时启用、禁用或删除 Key
- 高频请求需做好节流
- 控制台密钥管理页面提供完整的调用示例
- 共享实例的免费版有 3.6 万次/小时请求上限，开发版 7.2 万次/小时
