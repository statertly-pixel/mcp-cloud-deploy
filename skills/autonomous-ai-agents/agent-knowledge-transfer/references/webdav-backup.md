# WebDAV Backup Reference — Hermes Data Archival

Complete script template for backing up Hermes data to a WebDAV server.
Tested with Jianguoyun (坚果云). Adjust credentials and paths for your server.

## Core Pattern (Python, stdlib only)

```python
import base64, os, tarfile, tempfile, time, urllib.request, urllib.parse, zipfile
from io import BytesIO
from pathlib import Path

WEBDAV_URL = "https://dav.jianguoyun.com/dav/"
USERNAME   = "your@email.com"
PASSWORD   = "your-app-password"

HERMES_DIR = os.path.expanduser("~/AppData/Local/hermes")  # Windows
# HERMES_DIR = os.path.expanduser("~/.hermes")              # Linux/macOS
BACKUP_PREFIX = "hermes_backup"
MAX_RETRIES = 3

def auth_header():
    creds = f"{USERNAME}:{PASSWORD}"
    return {"Authorization": "Basic " + base64.b64encode(creds.encode()).decode()}

def webdav_request(method, url, data=None, headers=None, timeout=120):
    req_headers = auth_header()
    if headers:
        req_headers.update(headers)
    for attempt in range(MAX_RETRIES):
        try:
            req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            if e.code in (405, 409, 404, 403, 423):
                return e.code, e.read()
            if attempt < MAX_RETRIES - 1:
                time.sleep(2 ** attempt)
        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                time.sleep(2 ** attempt)
            else:
                raise
    return None, b""

def ensure_dir(url_path):
    """MKCOL the directory. OK if already exists (405)."""
    full_url = urllib.parse.urljoin(WEBDAV_URL, url_path.lstrip("/"))
    try:
        req = urllib.request.Request(full_url, method="MKCOL", headers=auth_header())
        urllib.request.urlopen(req, timeout=30)
    except urllib.error.HTTPError as e:
        if e.code != 405:
            print(f"  ⚠ MKCOL {url_path} -> HTTP {e.code}")

def put_file(local_path, url_path):
    """Upload a single file. Returns True on success."""
    full_url = urllib.parse.urljoin(WEBDAV_URL, url_path.lstrip("/"))
    with open(local_path, "rb") as f:
        data = f.read()
    headers = auth_header()
    headers["Content-Type"] = "application/octet-stream"
    for attempt in range(MAX_RETRIES):
        try:
            req = urllib.request.Request(full_url, data=data, headers=headers, method="PUT")
            with urllib.request.urlopen(req, timeout=300) as resp:
                status = resp.status
            ok = status in (201, 204)
            print(f"  {'✓' if ok else '⚠'} {url_path} ({len(data)/1024/1024:.1f} MB)")
            return ok
        except urllib.error.HTTPError as e:
            if attempt < MAX_RETRIES - 1:
                time.sleep(2 ** attempt)
            else:
                print(f"  ✗ {url_path} -> HTTP {e.code}")
                return False
    return False
```

### `upload_tree` — Directory upload with correct URL prefix

> **⚠️ Pitfall:** When uploading a subdirectory to a prefixed remote path (e.g.
> `hermes_backup/20260702_133253/memories/`), the recursive walk must prepend
> the remote prefix to every file and subdirectory URL. It is incorrect to
> construct URLs only from `os.path.relpath()` — that drops the prefix,
> causing files to land at the WebDAV root instead of inside the backup dir.

```python
def upload_tree(local_base, rel_path, url_prefix=""):
    abs_path = os.path.join(local_base, rel_path)
    if not os.path.exists(abs_path):
        return
    if not url_prefix:
        url_prefix = rel_path.rstrip("/")
    url_prefix = url_prefix.rstrip("/")
    ensure_dir(url_prefix + "/")

    for root, dirs, files in os.walk(abs_path):
        for d in dirs:
            ensure_dir(url_prefix + "/" + d + "/")   # ← must include prefix
        for f in files:
            put_file(os.path.join(root, f),
                     url_prefix + "/" + f)           # ← must include prefix
```

### Compression helpers

```python
def compress_tar_gz(name, paths, hermes_dir, url_prefix):
    """Compress a list of files into tar.gz and upload."""
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    archive_name = f"{name}_{timestamp}.tar.gz"
    buf = BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for item in paths:
            ap = os.path.join(hermes_dir, item)
            if os.path.exists(ap):
                tar.add(ap, arcname=item)
    size = buf.tell()
    with tempfile.NamedTemporaryFile(delete=False, suffix=".tar.gz") as tmp:
        tmp.write(buf.getvalue()); tmp_path = tmp.name
    try:
        put_file(tmp_path, f"{url_prefix}/{archive_name}")
    finally:
        os.unlink(tmp_path)

def compress_zip(local_path, url_prefix):
    """Compress a single file into ZIP and upload."""
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    base_name = os.path.basename(local_path)
    zip_name = f"{base_name}_{timestamp}.zip"
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(local_path, arcname=base_name)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as tmp:
        tmp.write(buf.getvalue()); tmp_path = tmp.name
    try:
        put_file(tmp_path, f"{url_prefix}/{zip_name}")
    finally:
        os.unlink(tmp_path)
```

### Orchestration — full backup run

```python
def run_backup():
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    backup_dir = f"{BACKUP_PREFIX}/{timestamp}/"

    # 1. Create remote dir structure
    ensure_dir(f"{BACKUP_PREFIX}/")
    ensure_dir(f"{backup_dir}")
    ensure_dir(f"{backup_dir}memories/")
    ensure_dir(f"{backup_dir}sessions/")
    ensure_dir(f"{backup_dir}scripts/")
    ensure_dir(f"{backup_dir}cron/")

    # 2. Small files — direct PUT
    for f in ["config.yaml", "SOUL.md", ".env", "kanban.db", "verification_evidence.db"]:
        p = os.path.join(HERMES_DIR, f)
        if os.path.exists(p):
            put_file(p, f"{backup_dir}{f}")

    # 3. Directory trees — upload_tree
    upload_tree(HERMES_DIR, "memories/", f"{backup_dir}memories/")
    upload_tree(HERMES_DIR, "sessions/", f"{backup_dir}sessions/")
    upload_tree(HERMES_DIR, "scripts/", f"{backup_dir}scripts/")

    # 4. Cron jobs
    cron_file = os.path.join(HERMES_DIR, "cron/jobs.json")
    if os.path.exists(cron_file):
        put_file(cron_file, f"{backup_dir}cron/jobs.json")

    # 5. Skills — compressed (500+ files)
    skills_dir = os.path.join(HERMES_DIR, "skills")
    if os.path.exists(skills_dir):
        skill_paths = []
        for root, dirs, files in os.walk(skills_dir):
            for f in files:
                skill_paths.append(os.path.relpath(os.path.join(root, f), HERMES_DIR))
        compress_tar_gz("skills", skill_paths, HERMES_DIR, backup_dir)

    # 6. State DB — compressed (largest file, ~80 MB → 35 MB)
    compress_zip(os.path.join(HERMES_DIR, "state.db"), backup_dir)

    print(f"✅ Backup complete: {WEBDAV_URL}{backup_dir}")
```

## Cron Scheduling

Use the `cronjob` tool for recurring backups:

```python
# From an agent session:
cronjob(
    action="create",
    name="webdav-backup",
    schedule="every 24h",
    enabled_toolsets=["terminal"],
    prompt="Run python3 C:/Users/state/AppData/Local/hermes/scripts/webdav_backup.py --force"
)
```

## Verification

After uploading, verify the remote contents:

```bash
# List backup directories
curl -u "user:pass" -X PROPFIND "https://dav.jianguoyun.com/dav/hermes_backup/" \
  -H "Depth: 1" -s | grep -oP '<d:href>[^<]+</d:href>'

# List files in a specific backup
curl -u "user:pass" -X PROPFIND "https://dav.jianguoyun.com/dav/hermes_backup/20260702_133253/" \
  -H "Depth: 1" -s | grep -oP '<d:href>[^<]+</d:href>'

# Verify a file download
curl -u "user:pass" -O "https://dav.jianguoyun.com/dav/hermes_backup/20260702_133253/config.yaml" -s
```

## Full Script

The complete, tested script lives at:
- **Windows:** `%LOCALAPPDATA%/hermes/scripts/webdav_backup.py`
- Supports: `--dry-run`, `--force`, `--no-db`
