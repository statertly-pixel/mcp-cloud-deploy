# Unified MCP Gateway — Complete Reference

## Overview

A single HTTP server that aggregates multiple MCP backends behind one URL. Routes each `tools/call` to the correct backend based on tool name. Supports in-process engines, HTTP proxy, and stdio subprocess backends.

## Reference Script

Full production script at `C:\Users\state\hermes-mcp\unified_gateway.py` (v2 — HTTP proxy only, no subprocess management).

## Architecture (v2 — HTTP Proxy Pattern)

```
Unified Gateway (:8933)
  ├── GET  /health   → JSON status per backend
  ├── POST /         → MCP JSON-RPC (initialize / tools/list / tools/call)
  │
  ├── In-process: EmotionEngine (8 tools)
  │   ├── get_emotion_temperature / affect_emotion / express_feeling
  │   ├── get_personality_profile / get_emotion_insight
  │   ├── set_personality_trait / observe_user_input / get_emotion_history
  │
  ├── HTTP proxy → Chrome Bridge (:9224)
  │   └── chrome_navigate / chrome_get_web_content
  │
  └── HTTP proxy → Computer-Ctrl Gateway (:8932)
      └── screenshot, mouse, keyboard, OCR, window, clipboard, screen analysis (43 tools)
```

## Key Design Decisions

### Proxy helper uses stdlib urllib

```python
def proxy_to(url, request, timeout=30):
    body = json.dumps(request, ensure_ascii=False).encode("utf-8")
    try:
        req = urllib.request.Request(url, data=body,
            headers={"Content-Type":"application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        logger.warning(f"{url} proxy error: {e}")
        return {"jsonrpc":"2.0","id":request.get("id"),
                "error":{"code":-32000,"message":f"{url}: {e}"}}
```

### Tool routing by name set

```python
EMOTION_NAMES = {"get_emotion_temperature", "affect_emotion", "express_feeling",
                 "get_personality_profile", "get_emotion_insight",
                 "set_personality_trait", "observe_user_input", "get_emotion_history"}
CHROME_NAMES = {"chrome_navigate", "chrome_get_web_content"}
```

### Tools list aggregation

Fetches from all backends on every `tools/list` call. Gracefully skips unavailable backends.

### Graceful degradation

If a backend is down, its tools are omitted from the list and tool calls return error JSON — the gateway itself stays up.

## Port Allocation Convention

| Port | Service | Purpose |
|------|---------|---------|
| 8932 | Computer-Control Gateway | Mouse, keyboard, screen, OCR, window |
| 8933 | **Unified Gateway** | **Single entry point — all tools** |
| 9223 | Chrome CDP | Chrome DevTools Protocol debug |
| 9224 | Chrome MCP Bridge | chrome_navigate, chrome_get_web_content |

## Kelivo Config

```json
{
  "baseUrl": "http://192.168.1.88:8933",
  "type": "streamableHttp"
}
```

## Verification

```bash
# Health
curl http://127.0.0.1:8933/health

# List tools (~53)
curl -X POST http://127.0.0.1:8933/ -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'

# Emotion
curl -X POST http://127.0.0.1:8933/ -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"get_emotion_temperature","arguments":{}}}'

# Chrome
curl -X POST http://127.0.0.1:8933/ -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"chrome_get_web_content","arguments":{}}}'

# Computer
curl -X POST http://127.0.0.1:8933/ -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"get_screen_size","arguments":{}}}'
```
