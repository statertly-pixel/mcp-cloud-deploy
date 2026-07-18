#!/usr/bin/env python3
"""
Skills Repository MCP Server v1.0
让手机 Agent (Kelivo) 通过 MCP 按需加载 Hermes skills。
纯 stdlib，零外部依赖。
Port 8940

Tools:
  list_skills     — 列出所有 skills，可按分类筛选
  get_skill       — 获取某个 skill 的完整内容（含 linked files）
  search_skills   — 关键字搜索 skills
  get_system_prompt — 将选中的 skills 打包成一段系统提示文本
"""

import json, os, sys, re, logging, socketserver, time
from http.server import BaseHTTPRequestHandler
from pathlib import Path

PORT = 8940
BASE = Path(__file__).parent
SKILLS_DIR = BASE / "skills"

LOG_FILE = Path("/var/log/mcp/skills-mcp.log") if os.name != "nt" else Path.home() / "AppData/Local/hermes/logs/skills-mcp.log"
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(str(LOG_FILE), encoding="utf-8"), logging.StreamHandler(sys.stderr)])
logger = logging.getLogger("skills-mcp")


# ─── Skill Index (cached in memory) ─────────────────────────────────
def parse_frontmatter(text):
    """Parse YAML frontmatter from a SKILL.md file."""
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n(.*)', text, re.DOTALL)
    if not m:
        return {}, text
    fm = {}
    for line in m.group(1).split('\n'):
        if ':' in line:
            k, v = line.split(':', 1)
            fm[k.strip()] = v.strip().strip('"\'')
    return fm, m.group(2).strip()

def build_index():
    """Scan skills directory and build a searchable index."""
    index = []
    skills_dir = SKILLS_DIR
    if not skills_dir.is_dir():
        logger.warning(f"Skills directory not found: {skills_dir}")
        return index

    # Walk all categories / direct skills
    for entry in sorted(skills_dir.iterdir()):
        if entry.is_dir():
            # Check if this is a category dir (contains subdirs with SKILL.md)
            has_subdirs = any(d.is_dir() for d in entry.iterdir())
            if has_subdirs:
                # Category: skills/<category>/<skill-name>/
                for skill_dir in sorted(entry.iterdir()):
                    if skill_dir.is_dir():
                        _index_skill(skill_dir, entry.name, index)
            else:
                # Direct skill: skills/<skill-name>/
                _index_skill(entry, "", index)
        elif entry.name == "SKILL.md" and entry.parent == skills_dir:
            # Root-level skill
            _index_skill(entry.parent, "", index)
    return index

def _index_skill(skill_dir, category, index):
    """Index a single skill directory."""
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return

    text = skill_md.read_text("utf-8", errors="replace")
    fm, body = parse_frontmatter(text)

    name = fm.get("name", skill_dir.name)
    desc = fm.get("description", body[:150].strip())

    # Find linked files
    linked = {}
    for sub in ["references", "templates", "scripts"]:
        subdir = skill_dir / sub
        if subdir.is_dir():
            files = sorted(f.relative_to(skill_dir).as_posix()
                          for f in subdir.rglob("*") if f.is_file())
            if files:
                linked[sub] = files

    index.append({
        "name": name,
        "category": category or fm.get("category", ""),
        "description": desc[:200],
        "tags": [t.strip() for t in fm.get("tags", "").split(",") if t.strip()] if "tags" in fm else [],
        "path": str(skill_md.relative_to(BASE)),
        "dir": str(skill_dir.relative_to(BASE)),
        "linked_files": linked,
        "body_preview": body[:300],
    })


# ─── Load index at startup ─────────────────────────────────────────
SKILL_INDEX = build_index()
logger.info(f"Indexed {len(SKILL_INDEX)} skills")

def get_full_skill(name):
    """Get full content of a skill by name (fuzzy match)."""
    # Exact match first
    for s in SKILL_INDEX:
        if s["name"] == name:
            skill_path = BASE / s["path"]
            if skill_path.is_file():
                text = skill_path.read_text("utf-8", errors="replace")
                fm, body = parse_frontmatter(text)
                return {"name": s["name"], "category": s["category"],
                        "description": s["description"],
                        "frontmatter": fm, "body": body,
                        "linked_files": s["linked_files"],
                        "dir": s["dir"]}
    # Fuzzy match
    name_lower = name.lower()
    for s in SKILL_INDEX:
        if name_lower in s["name"].lower() or name_lower in s["description"].lower():
            skill_path = BASE / s["path"]
            if skill_path.is_file():
                text = skill_path.read_text("utf-8", errors="replace")
                fm, body = parse_frontmatter(text)
                return {"name": s["name"], "category": s["category"],
                        "description": s["description"],
                        "frontmatter": fm, "body": body,
                        "linked_files": s["linked_files"],
                        "dir": s["dir"]}
    return None

def get_linked_file(skill_dir, file_path):
    """Read a linked file from a skill's subdirectory."""
    full_path = BASE / skill_dir / file_path
    if full_path.is_file() and full_path.read_bytes()[:4] != b'\x89PNG':  # skip binary
        return full_path.read_text("utf-8", errors="replace")
    return None


# ─── MCP Tools Definition ───────────────────────────────────────────
TOOLS = [
    {
        "name": "list_skills",
        "description": "列出所有可用的 skills，可按分类筛选",
        "inputSchema": {
            "type": "object",
            "properties": {
                "category": {"type": "string", "description": "可选：按分类筛选（如 creative, software-development, research 等）"}
            },
        }
    },
    {
        "name": "get_skill",
        "description": "获取某个 skill 的完整内容，含 frontmatter、正文和 linked files",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Skill 名称（支持模糊匹配）"}
            },
            "required": ["name"]
        }
    },
    {
        "name": "search_skills",
        "description": "按关键词搜索 skills，返回匹配的 skill 列表",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索关键词"}
            },
            "required": ["query"]
        }
    },
    {
        "name": "get_system_prompt",
        "description": "将选中的 skills 打包成一段可直接注入 agent 上下文/系统提示的文本",
        "inputSchema": {
            "type": "object",
            "properties": {
                "skills": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "要打包的 skill 名称列表"
                }
            },
            "required": ["skills"]
        }
    },
    {
        "name": "get_linked_file",
        "description": "获取某个 skill 的附属文件（reference/template/script）内容",
        "inputSchema": {
            "type": "object",
            "properties": {
                "skill_name": {"type": "string", "description": "Skill 名称"},
                "file_path": {"type": "string", "description": "文件路径，如 references/api.md 或 templates/config.yaml"}
            },
            "required": ["skill_name", "file_path"]
        }
    },
]


# ─── MCP HTTP Handler ───────────────────────────────────────────────
class SkillsMCPHandler(BaseHTTPRequestHandler):
    server_version = "SkillsMCP/1.0"

    def _json(self, status, payload):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", len(data))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        # Health check
        if self.path == "/health":
            self._json(200, {"status": "ok", "skills_count": len(SKILL_INDEX)})
            return
        self._json(404, {"error": "Use POST for MCP"})

    def do_POST(self):
        path = self.path.rstrip("/")
        if path not in ("", "/mcp"):
            self._json(404, {"error": "Not Found"})
            return

        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        try:
            req = json.loads(body.decode("utf-8"))
        except json.JSONDecodeError:
            self._json(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
            return

        rid = req.get("id")
        method = req.get("method", "")

        if method == "initialize":
            ci = req.get("params", {}).get("clientInfo", {})
            logger.info(f"Client connected: {ci.get('name','?')} v{ci.get('version','?')}")
            self._json(200, {
                "jsonrpc": "2.0", "id": rid,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "Skills MCP Repository", "version": "1.0.0"}
                }
            })
        elif method == "notifications/initialized":
            self._json(200, {"jsonrpc": "2.0"})
        elif method == "tools/list":
            self._json(200, {"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}})
        elif method == "tools/call":
            params = req.get("params", {})
            name = params.get("name", "")
            args = params.get("arguments", {})
            result = self._handle_tool(name, args)
            self._json(200, {"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": result}]}})
        else:
            self._json(200, {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Method not found: {method}"}})

    def _handle_tool(self, name, args):
        try:
            if name == "list_skills":
                category = args.get("category", "")
                if category:
                    filtered = [s for s in SKILL_INDEX if s["category"] == category]
                else:
                    filtered = SKILL_INDEX
                lines = [f"📂 {s['category'] or 'uncategorized'} / {s['name']} — {s['description']}" for s in filtered]
                cats = set(s["category"] for s in SKILL_INDEX)
                header = f"Skills 总数: {len(SKILL_INDEX)}\n分类: {', '.join(sorted(c for c in cats if c))}\n" + ("=" * 50)
                return header + "\n" + "\n".join(lines) if lines else "（空）"

            elif name == "get_skill":
                skill_name = args.get("name", "")
                skill = get_full_skill(skill_name)
                if not skill:
                    return f"未找到 skill: {skill_name}\n可用: {', '.join(s['name'] for s in SKILL_INDEX[:20])}..."
                parts = [
                    f"# {skill['name']}",
                    f"分类: {skill['category']}",
                    f"描述: {skill['description']}",
                    "---",
                    skill["body"]
                ]
                if skill["linked_files"]:
                    parts.append("\n---\n📎 附属文件:")
                    for sub_type, files in skill["linked_files"].items():
                        parts.append(f"  {sub_type}/: {', '.join(files)}")
                return "\n".join(parts)

            elif name == "search_skills":
                query = args.get("query", "").lower()
                if not query:
                    return "请输入搜索关键词"
                matches = [s for s in SKILL_INDEX
                          if query in s["name"].lower()
                          or query in s["description"].lower()
                          or query in s["category"].lower()
                          or any(query in t.lower() for t in s["tags"])]
                if not matches:
                    return f"未找到包含 '{query}' 的 skill"
                lines = [f"📂 {s['category']} / {s['name']} — {s['description']}" for s in matches]
                return f"找到 {len(matches)} 个匹配:\n" + "\n".join(lines)

            elif name == "get_system_prompt":
                skill_names = args.get("skills", [])
                if not skill_names:
                    return "请指定至少一个 skill 名称"
                parts = ["以下是你可用的工作流程和专业知识技能。当你遇到相关任务时请参考：\n"]
                for sn in skill_names:
                    skill = get_full_skill(sn)
                    if skill:
                        parts.append(f"━━━ {skill['name']} ━━━")
                        parts.append(skill["description"])
                        parts.append(skill["body"][:2000])  # truncate for prompt size
                        parts.append("")
                if len(parts) == 1:
                    return "未找到任何指定的 skill"
                return "\n".join(parts)

            elif name == "get_linked_file":
                skill_name = args.get("skill_name", "")
                file_path = args.get("file_path", "")
                skill = get_full_skill(skill_name)
                if not skill:
                    return f"Skill not found: {skill_name}"
                content = get_linked_file(skill["dir"], file_path)
                return content or f"File not found: {file_path}"

            else:
                return f"Unknown tool: {name}"

        except Exception as e:
            logger.exception(f"Error handling {name}")
            return f"Error: {e}"


# ─── Server ──────────────────────────────────────────────────────────
class ThreadedServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True

def main():
    server = ThreadedServer(("0.0.0.0", PORT), SkillsMCPHandler)
    logger.info(f"Skills MCP Server running on port {PORT}")
    logger.info(f"Skills directory: {SKILLS_DIR}")
    logger.info(f"Indexed {len(SKILL_INDEX)} skills")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()

if __name__ == "__main__":
    main()
