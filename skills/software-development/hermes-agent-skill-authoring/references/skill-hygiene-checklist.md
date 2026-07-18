# Skill Library Hygiene Checklist

Periodically audit your Hermes skill library to keep it clean, deduplicated, and free of format issues. Run this checklist when the library has grown significantly or when the user asks you to organize skills.

## 1. Take Inventory

```bash
# Count total skills
find ~/AppData/Local/hermes/skills -name "SKILL.md" | wc -l

# List all categories
ls -d ~/AppData/Local/hermes/skills/*/
for cat in ~/AppData/Local/hermes/skills/*/; do
  count=$(ls "$cat" 2>/dev/null | wc -l)
  echo "  $(basename $cat): $count"
done

# Check description field via skills_list tool
# (or grep frontmatter directly)
grep -h "^description:" ~/AppData/Local/hermes/skills/*/*/SKILL.md 2>/dev/null
```

## 2. Detect Empty/Placeholder Skills

Skills with `"---"` as description or only YAML frontmatter with no body:

```bash
# Empty descriptions (YAML "---" or empty)
grep -rl "description:.*---" ~/AppData/Local/hermes/skills/ --include="SKILL.md" 2>/dev/null

# Check for skills with only frontmatter (no body content)
grep -rl "^---$" ~/AppData/Local/hermes/skills/*/*/SKILL.md 2>/dev/null
```

## 3. Detect Format Issues

### UTF-8 BOM in SKILL.md

A BOM (`EF BB BF`) at byte 0 causes `skills_list` to show `"---"` as description even when the YAML has a real description:

```bash
# Find BOM-affected skills
grep -rl $'\xEF\xBB\xBF' ~/AppData/Local/hermes/skills/ --include="SKILL.md" 2>/dev/null

# Fix all BOM issues
for f in $(grep -rl $'\xEF\xBB\xBF' ~/AppData/Local/hermes/skills/ --include="SKILL.md"); do
  sed -i '1s/^\xEF\xBB\xBF//' "$f"
done
```

## 4. Detect Duplicates

Check for skills with similar descriptions or names:

```bash
# List all skill names + descriptions
for d in ~/AppData/Local/hermes/skills/*/*/; do
  name=$(basename "$d")
  desc=$(grep "^description:" "$d/SKILL.md" 2>/dev/null | head -1)
  echo "$name | $desc"
done
```

**Look for these common duplicate patterns:**
- Same name in different categories (rare, but check)
- Different names with very similar descriptions
- Same function implemented with different tech stacks (e.g., `powerpoint` via Python vs `powerpoint-editor` via Node.js — complementary, keep both)
- Skills that differ only by target platform (e.g., `bilibili-toolbox` vs a generic `video-tool`)

## 5. Detect Conflicts

Skills that contradict each other in approach or recommendations:

- Check for opposite advice (e.g., `web-agent` says "use FlClash proxy" vs another skill saying "never use proxy")
- Check for conflicting file paths or config locations
- Check for overlapping triggers that could cause both to fire

## 6. Category Distribution Review

```bash
for cat in ~/AppData/Local/hermes/skills/*/; do
  count=$(ls "$cat" 2>/dev/null | wc -l)
  echo "$(basename $cat): $count"
done
```

**Yellow flags:**
- A category with >12 skills may be too broad — consider subcategories
- Categories with 1-2 skills may be prematurely split — consider merging into a parent
- A catch-all category (e.g., `productivity`) with widely varied skills may need splitting

## 7. Content Quality Check

For each skill, verify:

- [ ] Frontmatter starts at byte 0 with `---` (no BOM, no blank line)
- [ ] `description` ≤ 1024 chars, starts with "Use when..."
- [ ] Non-empty body after closing `---`
- [ ] `version`, `author`, `license`, `metadata` present
- [ ] Has `## Common Pitfalls` section
- [ ] Has `## Verification Checklist`
- [ ] No stale or environment-specific instructions (absolute paths, hardcoded versions)
- [ ] Related skills still exist (check `related_skills`)

## 8. Generate Report

After completing the audit, output a structured report:

```markdown
# Skill Library Audit Report

| Metric | Value |
|--------|-------|
| Total skills | N |
| Categories | N |
| Empty skills | N |
| BOM issues | N |
| Duplicate pairs | N |
| Conflicts | N |
```
