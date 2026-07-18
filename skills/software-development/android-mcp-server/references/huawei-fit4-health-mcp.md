# Huawei Fit 4 → Gadgetbridge → MCP → Kelivo

Session-specific integration workflow for connecting a Huawei Fit 4 smart band to the Kelivo phone agent via MCP.

## Device Stack

| Layer | Component | Status |
|-------|-----------|--------|
| Watch | Huawei Watch Fit 4 | Gadgetbridge support: **feature most**, pair free |
| Data bridge | Gadgetbridge (nodomain.freeyourgadget.gadgetbridge) | v0.92.2, F-Droid |
| Runtime | Termux (com.termux) | v0.118.3, GitHub release |
| MCP Server | Python server.py | Triple-backend (mock/gadgetbridge/huawei-api) |
| Agent | Kelivo (com.psyche.kelivo) | v1.1.17, Flutter, MCP-supporting |

## Data Sources Comparison

| Source | Access Method | Data Types | Requires |
|--------|--------------|------------|----------|
| Gadgetbridge DB | SQLite (exported) | HR, steps, sleep | Pairing in GB, export DB to shared storage |
| Huawei Health Kit API | REST (OAuth2) | HR, sleep, SpO2, stress, temp, ECG, workouts | Huawei Developer account + Health Kit enabled |
| Mock | Built-in | Full synthetic data | Nothing (testing only) |

## Gadgetbridge Export Path

After pairing the Huawei Fit 4 in Gadgetbridge:

1. Open Gadgetbridge → Settings → Export database
2. File saved to: `/sdcard/gadgetbridge/` or `/storage/emulated/0/gadgetbridge/`
3. Reference from MCP server: `export GB_DB=/storage/emulated/0/gadgetbridge/gadgetbridge.db`

**Key tables** (from Gadgetbridge schema analysis):
- `HUAMI_HR_DATA` — timestamp, heart_rate
- `HUAMI_STEPS_DATA` — timestamp, steps
- `MI_BAND_ACTIVITY_SAMPLE` — raw activity samples (sleep detection)
- `DEVICE` — name, model, firmware

## Huawei Health Kit MCP Server (Cloud Path)

The open-source project [SabaTech-dev/huawei-health-mcp](https://github.com/SabaTech-dev/huawei-health-mcp) provides:

**Backend** (FastAPI Python, port 8080):
- OAuth2 authentication with Huawei
- REST endpoints: `/api/v1/heart-rate`, `/sleep`, `/spo2`, `/steps`, `/stress`, `/temperature`, `/workouts`, `/summary`
- SQLite storage for cached data
- Docker deployment supported

**MCP Server** (TypeScript, stdio transport):
- 9 MCP tools matching the REST endpoints
- Forwards calls to backend API
- Configurable via `API_URL` and `API_TOKEN`

**Android OAuth Bridge** (Kotlin):
- Minimal app for Health Kit authorization
- Forwards OAuth code to backend callback URL

## Phone Deployment Constraints (OnePlus PJE110, Android 16/ColorOS)

| Constraint | Workaround |
|------------|------------|
| `adb install` blocked by OEM dialog | Use session-based API: `pm install-create/write/commit` |
| Termux on Play Store unavailable | Install from F-Droid or GitHub releases |
| Termux can't read `/sdcard/` initially | Run `termux-setup-storage` (accept permission dialog) |
| Background process killed | `termux-wake-lock` + battery optimization exclusion |
| `install_non_market_apps=0` by default | `settings put global install_non_market_apps 1` |

## MCP Tools Exposed

### Health Data Tools (from Python server's MockBackend)

| Tool | Output |
|------|--------|
| `get_heart_rate` | instantaneous, continuous, resting, exercise HR |
| `get_sleep_data` | deep/light/REM duration, quality score |
| `get_spo2` | avg/min SpO2 |
| `get_steps` | total steps, distance, calories |
| `get_stress` | avg/max stress, trend |
| `get_temperature` | skin temperature, night avg |
| `get_workout_history` | workout list with duration/distance/calories |
| `get_health_summary` | composite daily/weekly report |
| `get_backend_info` | active backend + connection status |

### Emotion MCP Tools (from session companion server)

Discovered via "人机恋 MCP" search pattern on GitHub and Xiaohongshu.

| Tool | Purpose |
|------|---------|
| `get_emotion_temperature` | Neurotransmitter state + 5-dimension emotional analysis |
| `express_feeling` | Generate emotional expression text from current state |
| `affect_emotion` | Apply interaction type (13 types) to change emotional state |
| `get_emotion_history` | Recent emotion changes with timestamps |
| `get_personality_profile` | 6-trait personality configuration |
| `set_personality_trait` | Adjust a personality trait (warmth, playfulness, etc.) |
| `reset_emotion` | Reset all neurotransmitters to default |
| `get_emotion_insight` | Combined analysis: emotion + personality + recommended interaction |

Server location:
- Desktop: `C:\Users\state\hermes-mcp\emotion_mcp\emotion_server.py`
- Phone: `/sdcard/hermes-mcp/emotion_mcp/emotion_server.py`

### Emotion Engine Parameters

8 neurotransmitters, each with [0.0, 1.0] range, natural decay toward 0.5:
- Dopamine, Serotonin, Cortisol, Oxytocin, Adrenaline, Endorphin, Norepinephrine, GABA

5 composite dimensions: pleasure, arousal, dominance, intimacy, stress

13 interaction types: greeting, praise, care, joke, sad, angry, missing, surprise, comfort, praise_appearance, deep_talk, ignore, affection

### FlClash Control MCP (Session Addition)

**Server**: `C:\Users\state\hermes-mcp\flclash_mcp\flclash_server.py`
**Phone**: `/sdcard/hermes-mcp/flclash_mcp/flclash_server.py`
**Deployed**: 2026-07-16

Allows Kelivo to control FlClash (Clash proxy) via its REST API:
- 10 MCP tools including auto_route, check_site, add_proxy_rule, get_clash_status
- Built-in GFW site list: 11 categories, 200+ domains
- Smart routing: detect blocked site → auto-add proxy rule

Requires Termux to run (Clash API only accessible from localhost).

### FlClash Configuration Optimized (Session Addition)

**File**: `C:\Users\state\hermes-mcp\clash_config\flclash_optimized.yaml`
**Phone**: `/sdcard/Download/flclash_optimized.yaml`

Optimizations:
- URL-Test auto node selection (180s interval, 50ms tolerance)
- Fallback fault tolerance (120s health check)
- Banking app bypass (PROCESS-NAME rules for cmb.pb, com.android.bankabc, etc.)
- DoH DNS (Ali/Tencent primary, Google/Cloudflare fallback)
- TUN mode with system stack

### Xiaohongshu Discovery Reference

For discovering similar MCP tools:
```
Search: 人机恋 MCP
URL: https://www.xiaohongshu.com/search_result?keyword=人机恋%20MCP
```

Related GitHub projects found:
- wangxijie001/yoji (⭐367) — AI companion with emotion engine
- easlie114514/AICraft (⭐9) — Agent emotion frames (情绪画框)
