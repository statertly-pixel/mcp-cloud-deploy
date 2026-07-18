# FlClash Control MCP — Session Pattern Reference

## Complete FlClash MCP Server

**Location**: `C:\Users\state\hermes-mcp\flclash_mcp\flclash_server.py` (Desktop)  
**Phone**: `/sdcard/hermes-mcp/flclash_mcp/flclash_server.py`

### 10 MCP Tools

| Tool | HTTP Endpoint | Description |
|------|--------------|-------------|
| `check_site` | GET `/check?domain=` | Check if domain is in GFW list |
| `auto_route` | GET `/auto-route?domain=` | Detect + auto-add proxy rule |
| `add_proxy_rule` | POST `/add-proxy-rule` | Force domain through proxy |
| `add_direct_rule` | POST `/add-direct-rule` | Force domain bypass proxy |
| `search_blocked_list` | GET `/search?q=` | Search blocked site list |
| `get_blocked_sites` | GET `/blocked-list` | Full categorized site list |
| `get_clash_status` | GET `/clash-status` | FlClash/Clash core status |
| `get_current_rules` | GET `/rules` | Custom rules added this session |
| `get_proxy_groups` | GET `/proxy-groups` | Proxy groups + node state |
| `switch_proxy_node` | POST `/switch-node` | Switch active proxy node |

### GFW Blocked Site List (Full)

```python
BLOCKED_SITES = {
    "搜索引擎": ["google.com", "google.com.hk", "googleapis.com", "googlevideo.com",
                 "youtube.com", "youtu.be", "ytimg.com"],
    "社交网络": ["facebook.com", "twitter.com", "x.com", "instagram.com",
                 "telegram.org", "t.me", "discord.com", "reddit.com", "tiktok.com"],
    "AI与科技": ["openai.com", "chatgpt.com", "anthropic.com", "claude.ai",
                 "deepseek.com", "perplexity.ai", "github.com", "huggingface.co",
                 "stackoverflow.com", "npmjs.com", "pypi.org", "docker.com"],
    "流媒体": ["netflix.com", "spotify.com", "disneyplus.com", "twitch.tv",
               "primevideo.com", "hulu.com"],
    "开发工具": ["maven.org", "flutter.dev", "dart.dev", "cloudflare.com",
                 "vercel.com", "netlify.com", "jsdelivr.net"],
    "新闻媒体": ["bbc.com", "cnn.com", "nytimes.com", "bloomberg.com",
                 "theguardian.com", "reuters.com", "medium.com"],
    "维基百科": ["wikipedia.org", "wikimedia.org", "wikidata.org"],
    "地图出行": ["uber.com", "airbnb.com", "booking.com"],
    "学术研究": ["arxiv.org", "semanticscholar.org", "pubmed.ncbi.nlm.nih.gov",
                 "sci-hub.se", "scholar.google.com"],
    "支付金融": ["paypal.com", "stripe.com", "coinbase.com", "binance.com"],
    "其他常用": ["dropbox.com", "zoom.us", "slack.com", "figma.com", "canva.com",
                 "archive.org", "patreon.com"],
}
```

### Clash REST API Reference

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/version` | Clash version |
| GET | `/configs` | Current config |
| GET | `/proxies` | All proxies + groups |
| GET | `/proxies/{group}` | Specific proxy group |
| PUT | `/proxies/{group}` | Switch node in group |
| GET | `/rules` | Current rule list |
| POST | `/rules` | Add a rule (Premium only) |
| DELETE | `/rules/{index}` | Remove a rule (Premium only) |
| PUT | `/configs` | Reload config |

### Optimized Clash Config (flclash_optimized.yaml)

See `C:\Users\state\hermes-mcp\clash_config\flclash_optimized.yaml` or `/sdcard/Download/flclash_optimized.yaml`.

Key sections:
- **proxy-groups**: URL-Test (智能选择) + Fallback (故障转移) + Regional
- **rules**: Banking PROCESS-NAME bypass, China site DIRECT, proxy for blocked
- **dns**: DoH with Alibaba/Tencent/Cloudflare, geoip fallback
- **tun**: VPN mode with system stack
- **experimental**: ignore-resolve-fail, store-selected

### Testing the Clash API from Termux

```bash
# Check version
curl -s http://127.0.0.1:9090/version
# → {"version":"1.18.0","premium":true,...}

# List proxy groups
curl -s http://127.0.0.1:9090/proxies | python -c "
import json,sys
d = json.load(sys.stdin)
for name, data in d.get('proxies', {}).items():
    if data.get('type') in ('Selector', 'URLTest', 'Fallback'):
        print(f'{name} ({data[\"type\"]}): now={data.get(\"now\",\"?\")}')"

# Add a rule (Premium only)
curl -s -X POST http://127.0.0.1:9090/rules \
  -H "Content-Type: application/json" \
  -d '{"payload":"DOMAIN-SUFFIX,example.com,🚀 智能选择"}'
```

### Known Issues

| Issue | Workaround |
|-------|------------|
| Clash API not accessible from ADB shell | The API only binds to localhost. Only localhost processes (Termux) can reach it. |
| Dynamic rule addition requires Premium Clash | If `POST /rules` returns 404, the user must add rules manually in FlClash UI. Fall back to printing the rule text. |
| `auto_route` needs FlClash running | If FlClash is not connected, `get_clash_status` returns `disconnected`. Prompt user to open FlClash. |
| Clash API secret | If set in FlClash, add `Authorization: Bearer <secret>` header. Configure via `CLASH_SECRET` env var. |
