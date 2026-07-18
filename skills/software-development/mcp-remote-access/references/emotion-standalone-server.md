# Emotion MCP — Standalone Server Reference

A complete, production-ready example of Approach D (Pure Stdlib, Zero-Dependency MCP Server).

## Features

- 8 tools: emotion temperature, affect, express feeling, personality profile, insight, set trait, observe input, history
- Zero dependencies (only Python stdlib)
- Threaded HTTP server for concurrent clients
- Stateful emotion engine with neurotransmitter simulation
- Dynamic personality engine that learns from interactions

## Source

`C:\Users\state\hermes-mcp\emotion_mcp\emotion_standalone.py`

## Port

8934

## Kelivo Config

```json
{
  "baseUrl": "http://192.168.1.88:8934",
  "type": "streamableHttp"
}
```

## Verification

```bash
# Health
curl http://127.0.0.1:8934/

# List tools (should return 8)
curl -X POST http://127.0.0.1:8934/ -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'

# Get temperature
curl -X POST http://127.0.0.1:8934/ -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"get_emotion_temperature","arguments":{}}}'

# Affect emotion
curl -X POST http://127.0.0.1:8934/ -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"affect_emotion","arguments":{"interaction_type":"praise","intensity":0.8}}}'

# Get personality profile
curl -X POST http://127.0.0.1:8934/ -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"get_personality_profile","arguments":{}}}'

# Observe user input
curl -X POST http://127.0.0.1:8934/ -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"observe_user_input","arguments":{"text":"直接执行"}}}'
```

## Architecture

```
┌─ Handler (HTTP) ─────────────────────┐
│  do_POST()                            │
│    ├── initialize     → capabilities  │
│    ├── tools/list     → 8 tools       │
│    ├── tools/call     → route by name │
│    │   ├── get_emotion_* / affect_*   │
│    │   ├── express_feeling            │
│    │   ├── get_personality_*          │
│    │   ├── set_personality_trait      │
│    │   ├── observe_user_input         │
│    │   └── get_emotion_history        │
│    └── (unknown) → error              │
│  do_GET() → health status             │
│  do_OPTIONS() → CORS preflight        │
└──────────────────────────────────────┘
```

## Emotion Engine

8 neurotransmitter simulation:
- Dopamine (reward/pleasure) — praise, joke, affection
- Serotonin (mood/wellbeing) — praise, care, comfort
- Cortisol (stress) — affects, comfort reduces it
- Oxytocin (bonding/trust) — care, comfort, affection, greeting
- Adrenaline (excitement/alertness) — affects, joke
- Endorphin (pleasure/pain relief) — joke, affection

Temperature formula:
```
pleasure = dopamine*0.4 + serotonin*0.3 + endorphin*0.3
stress   = cortisol*0.5 + adrenaline*0.3
temp     = pleasure*0.6 + (1.0-stress)*0.4
```

Labels: 温暖(≥0.5) > 平和(≥0.2) > 中性(≥-0.2) > 低落(≥-0.5) > 寒冷(< -0.5)

## Personality Engine

Traits learned from interaction keywords:
- directness: triggered by 直接/执行/立刻/马上
- analytical_depth: triggered by 系统/框架/机制/模型

## Startup

```batch
start /HIGH /MIN pythonw.exe emotion_mcp\emotion_standalone.py
```

Auto-start included in `start_mcp_all.bat`.
