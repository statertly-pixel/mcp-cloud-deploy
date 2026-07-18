# Weixin / WeChat Gateway Setup — Technical Reference

## Architecture

Hermes connects to WeChat personal accounts via **Tencent's iLink Bot API** (`ilinkai.weixin.qq.com`). It is **not** a chatbot- official WeChat Official Account / WeCom / enterprise bot — it connects a personal WeChat account through the iLink bridge.

**Adapter file:** `gateway/platforms/weixin.py` (~2,400 lines)
**API base:** `https://ilinkai.weixin.qq.com`

## QR Login Flow

The `qr_login()` function (line 1003) drives the interactive login:

1. **Fetch QR code** — GET `ilink/bot/get_bot_qrcode?bot_type=3` → returns `qrcode` (hex token) and `qrcode_img_content` (liteapp URL).
2. **Render** — prints the liteapp URL, then renders a scannable QR code as ASCII art via the `qrcode` Python package's `print_ascii(invert=True)`.
3. **Poll** — GET `ilink/bot/get_qrcode_status?qrcode=<hex>` every second. Statuses:
   - `"wait"` — still waiting, prints `.`
   - `"scaned"` — user scanned in WeChat, waiting for on-device confirm
   - `"scaned_but_redirect"` — server redirected to a new host
   - `"expired"` — QR timed out, auto-refreshes up to 3 times
   - `"confirmed"` — login success, returns `{account_id, token, base_url, user_id}`
4. **Save** — credentials persisted to `~/.hermes/weixin/accounts/<account_id>.json` via `save_weixin_account()`.

## Credential Storage

```
~/.hermes/weixin/accounts/
  ├── <account_id>.json              # {token, base_url, user_id, saved_at}
  ├── <account_id>.sync.json         # get_updates_buf for long-poll resumption
  └── <account_id>.context-tokens.json  # context_tokens per peer (DM continuity)
```

File permissions are set to `0o600` (owner-only) on POSIX; silently skipped on Windows where NTFS ACLs apply instead.

## Adapter Config (config.yaml)

Configured under `gateway.platforms.weixin` or via env vars:

| Config key / env var | Default | Purpose |
|---|---|---|
| `extra.account_id` / `WEIXIN_ACCOUNT_ID` | `""` | Bot identity (from QR login) |
| `config.token` / `WEIXIN_TOKEN` | `""` | iLink auth token (from QR login) |
| `extra.base_url` / `WEIXIN_BASE_URL` | `https://ilinkai.weixin.qq.com` | iLink API host |
| `extra.cdn_base_url` / `WEIXIN_CDN_BASE_URL` | `https://novac2c.cdn.weixin.qq.com/c2c` | Media CDN host |
| `extra.send_chunk_delay_seconds` / `WEIXIN_SEND_CHUNK_DELAY_SECONDS` | `1.5` | Delay between multi-message sends |
| `extra.send_chunk_retries` / `WEIXIN_SEND_CHUNK_RETRIES` | `4` | Retries per chunk |
| `extra.dm_policy` / `WEIXIN_DM_POLICY` | `"open"` | DM mode: `open`, `allowlist`, `forbidden` |
| `extra.group_policy` / `WEIXIN_GROUP_POLICY` | `"disabled"` | Group mode: `enabled`, `disabled`, `allowlist` |
| `extra.allow_from` / `WEIXIN_ALLOWED_USERS` | `""` | Comma-separated user allowlist |
| `extra.split_multiline_messages` / `WEIXIN_SPLIT_MULTILINE_MESSAGES` | `false` | Split long messages per line |

## API Endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `ilink/bot/get_bot_qrcode?bot_type=3` | GET | Fetch login QR code |
| `ilink/bot/get_qrcode_status?qrcode=<hex>` | GET | Poll QR scan status |
| `ilink/bot/getupdates` | POST | Long-poll inbound messages |
| `ilink/bot/sendmessage` | POST | Send text/media messages |
| `ilink/bot/sendtyping` | POST | Show typing indicator |
| `ilink/bot/getconfig` | POST | Fetch typing ticket + config |
| `ilink/bot/getuploadurl` | POST | Get CDN upload URL for media |

## Media Handling

- Media is **AES-128-ECB** encrypted before upload and after download from the WeChat CDN.
- The `aes_key` is base64-encoded; may be 16 raw bytes or 32 hex chars.
- CDN URLs are verified against an allowlist to prevent SSRF: `novac2c.cdn.weixin.qq.com`, `wx.qlogo.cn`, `thirdwx.qlogo.cn`, `res.wx.qq.com`, `mmbiz.qpic.cn`, `mmbiz.qlogo.cn`.

## Session Exhaustion

When the iLink token is stale:
- iLink returns `errcode: -14` or `ret: -2 + errmsg: "unknown error"`
- The adapter detects this via `_is_stale_session_ret()` and sets `_session_expired = True`, triggering the gateway to mark the channel as broken.

**Fix:** Re-run `qr_login()` to get a fresh token. The old credentials in `%LOCALAPPDATA%/hermes/weixin/accounts/` are overwritten.

## Text Limitations

- **Max message length:** 2,000 chars (configurable in adapter's `MAX_MESSAGE_LENGTH`).
- Messages over the limit are split with `_pack_markdown_blocks_for_weixin()` — preserves code blocks and heading structure across chunks.
- **Inline markdown** is supported (fenced code blocks, tables, links, headings, bold/italic).
- **Message editing is NOT supported** (`SUPPORTS_MESSAGE_EDITING = False`) — WeChat cannot edit sent messages. Streaming falls back to "send final only."
