# Kelivo (com.psyche.kelivo) — APK Analysis

Analyzed from base.apk (54.5 MB) pulled from OnePlus PJE110, Android 16.

## Summary
| Field | Value |
|-------|-------|
| Package | `com.psyche.kelivo` |
| Version | **1.1.17** (versionCode=2061) |
| Installed | 2026-06-24 |
| Target SDK | 36 (Android 16) |
| Min SDK | 24 |
| Framework | **Flutter** (libflutter.so, flutter_assets/) |
| Architecture | arm64-v8a (primary) |
| Signing KeySets | 315 |

## Technology Stack
- **UI Framework**: Flutter (Lucide Icons, Cupertino Icons, Material Icons)
- **Native Code**: 2 DEX files (multi-dex, complex app)
- **ML/AI**: Google ML Kit (barcode scanning via play-services-mlkit-barcode-scanning)
- **Google Services**: play-services-base, play-services-basement, play-services-tasks
- **File Providers**:
  - `dev.fluttercommunity.plus.share.ShareFileProvider` (share)
  - `com.crazecoder.openfile.FileProvider` (file open)
  - `io.flutter.plugins.imagepicker.ImagePickerFileProvider` (image picker)

## AI Provider Icons (in assets/flutter_assets/assets/icons/)
Kelivo supports a massive range of AI providers:

**Major Western**: OpenAI, Anthropic (Claude), Google (Gemini), Meta, Mistral, Cohere, xAI (Grok), Perplexity, DeepSeek

**Chinese**: Qwen, Kimi, Doubao, StepFun, Zhipu, Zhipu2, Hunyuan, InternLM, Sensenova, Tencent QQ

**Platforms**: OpenRouter, SiliconFlow, aihubmix, 302ai, TensDAQ, KatKwaipilot

**Image**: Sora

**Search**: Bing, Brave, Bocha, DuckDuckGo, Exa, Jina, LinkUp, Metaso, SearXNG, Serper, Tavily

## Permissions (full list from dumpsys)

### Core capabilities from permissions:
| Permission | Purpose |
|------------|---------|
| `BLUETOOTH_CONNECT/SCAN/ADVERTISE` | BLE/Bluetooth device interaction |
| `ACCESS_FINE_LOCATION / COARSE_LOCATION` | Location |
| `ACCESS_BACKGROUND_LOCATION` | Background location |
| `CAMERA` | Photo/video capture |
| `RECORD_AUDIO` | Audio recording |
| `READ/WRITE_CONTACTS` | Contact access |
| `READ/WRITE_CALENDAR` | Calendar access |
| `READ/WRITE_CALL_LOG` | Call log access |
| `READ_SMS / SEND_SMS / RECEIVE_SMS/MMS/WAP_PUSH` | SMS operations |
| `CALL_PHONE / ANSWER_PHONE_CALLS / ACCEPT_HANDOVER` | Phone operations |
| `READ_PHONE_STATE / READ_PHONE_NUMBERS` | Device/phone identity |
| `POST_NOTIFICATIONS` | Notification management |
| `BODY_SENSORS / BODY_SENSORS_BACKGROUND` | Health sensors |
| `ACTIVITY_RECOGNITION` | Step/motion detection |
| `READ_EXTERNAL_STORAGE / WRITE_EXTERNAL_STORAGE` | Storage access |
| `READ_MEDIA_IMAGES / AUDIO / VIDEO` | Media access |
| `NEARBY_WIFI_DEVICES / UWB_RANGING / RANGING` | Nearby connectivity |
| `GET_INSTALLED_APPS` | Installed app list |
| `USE_SIP / PROCESS_OUTGOING_CALLS` | SIP/VoIP |

## Intents/Queries
The app queries/communicates with:
- `com.wakdev.wdnfc` (WakeDevice NFC)
- `com.netease.cloudmusic` (NetEase Cloud Music)
- `com.xingin.xhs` (Xiaohongshu / RED)
- `com.apkpure.aegon` (APKPure)
- `com.klcxkj.zqxy` (university-related app)
- `jp.pxv.android` (Pixiv)
- `com.moonshot.kimichat` (Kimi Chat)
- Various OPPO/ColorOS system apps

## MCP Readiness
- **No existing MCP infrastructure found** in the APK (no MCP-related files/classes)
- The app is a pure AI Agent client with direct API integrations
- MCP server embedding would need to be added as a new module
