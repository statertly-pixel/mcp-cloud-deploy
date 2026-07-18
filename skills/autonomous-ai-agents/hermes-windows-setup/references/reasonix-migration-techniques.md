# Reasonix → Hermes Migration Techniques

Captured from 2026-06-21 migration session.

## Exploring Reasonix Data Structure

Reasonix root: `D:\reasonix\`

| Directory | Contents |
|-----------|----------|
| `memory/global/` | User profile Markdown files (identity, health, interests, projects, relationships, communication style) |
| `skills/` | Skill directories each with SKILL.md |
| `persyst/persyst.db` | SQLite session store |
| `projects/.../sessions/` | JSONL session files (.jsonl + .meta + .ckpt + goal-state.json + telemetry.json) |
| `knowledge/` | Local knowledge base (baike/, wiki/, national-museum/, evolved/) |
| `config.toml` | Reasonix configuration (providers, bots, plugins, MCP servers) |
| `global/` | Desktop topic mappings (topic-titles.json, topic-title-sources.json) |
| `media-cookies/` | Login cookies for Bilibili/NetEase/Ximalaya |

## Scanning Session Files for Purpose

```bash
# Find first user message to determine session purpose
grep -n '"role":"user"' session.jsonl | head -1 | cut -d: -f1

# Get content
sed -n "${LINE}p" session.jsonl | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('content','')[:120])"
```

## Comparing Skill Contents (Hermes vs Reasonix)

Check if Reasonix skills were previously migrated to Hermes by looking for `source: reasonix-migration` in the YAML frontmatter.

## Handling Corrupted Memory Files

If the memory tool refuses `add`/`remove` with a "file on disk has content that wouldn't round-trip" error:

1. The file was written externally (bypassing the memory tool's entry-list format)
2. The file is still fully usable for context injection into prompts
3. To restore memory tool compatibility, rewrite the file as a simple §-delimited entry list
4. A snapshot backup is saved as `USER.md.bak.<timestamp>` — use as reference

## Fixing UTF-8 BOM in Skill Files

```bash
sed -i '1s/^\xEF\xBB\xBF//' path/to/SKILL.md
```

## Creating a Session Catalog

To categorize sessions by topic:
1. Extract date and model from filename (e.g. `20260620-061039.684422900-deepseek-v4-flash`)
2. Extract first user message for purpose
3. Group by category (deployment, software install, media, config, plan-mode)
