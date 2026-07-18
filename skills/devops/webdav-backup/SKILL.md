---
name: webdav-backup
description: Backup all Hermes data (sessions, memories, skills, config) to Jianguoyun WebDAV with auto-rotation. Includes script usage, cron schedule, and recovery procedures.
category: devops
tags: [backup, webdav, jianguoyun, hermes]
---

# WebDAV 坚果云备份

将 Hermes **全部数据**打包为单个 ZIP 上传到坚果云 WebDAV。
每次备份自动删除旧 ZIP，远程始终只有最新一份。

## 连接信息

- **服务器**: `https://dav.jianguoyun.com/dav/`
- **账号**: `statertly@outlook.com`
- **密码**: 见 memory 或 .env
- **远程文件**: `hermes_backup/hermes_backup_YYYYMMDD_HHMMSS.zip`

## 备份脚本

位于 `~/AppData/Local/hermes/scripts/webdav_backup.py`

### 用法

```bash
python3 ~/AppData/Local/hermes/scripts/webdav_backup.py       # 完整备份（需确认）
python3 ~/AppData/Local/hermes/scripts/webdav_backup.py --force  # 跳过确认
python3 ~/AppData/Local/hermes/scripts/webdav_backup.py --dry-run # 预览
```

### 备份内容（~111 MB raw → ~46 MB ZIP）

| 项目 | 大小 |
|------|------|
| `state.db` | 77 MB |
| `skills/` (564 文件) | 30 MB |
| `sessions/` (JSON 导出) | 3.3 MB |
| 配置/记忆/脚本/cron 等 | < 1 MB |

### 自动清理

每次备份前自动 DELETE 旧的 `.zip` 文件。

## 定时备份

cron job `webdav-backup` 每 24h 执行（script 模式，无 LLM 开销）。

## 恢复流程

```bash
# 1. 从 WebDAV 下载 ZIP
curl -u "user:pass" -O "https://dav.jianguoyun.com/dav/hermes_backup/hermes_backup_TIMESTAMP.zip"

# 2. 解压到 Hermes 目录
unzip -o hermes_backup_TIMESTAMP.zip -d ~/AppData/Local/hermes/

# 3. 恢复后 state.db 等文件直接可用
```

> **重要**：解压后 state.db、.env、config.yaml 等覆盖回 `~/AppData/Local/hermes/`，重启 Hermes 即可读取旧会话。
