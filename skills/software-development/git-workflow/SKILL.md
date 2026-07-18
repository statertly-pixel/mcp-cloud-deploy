---
name: git-workflow
description: "Git workflow for Hermes Agent — fundamental operations, branching strategy, conflict resolution, commit best practices, and Windows-specific git configuration."
version: 1.0.0
author: Vivica
tags: [git, workflow, version-control, best-practices, windows]
category: software-development
---

# Git Workflow for Hermes Agent

This skill defines how Hermes Agent works with Git on this Windows machine. Load it whenever a task involves git operations, version control, or project setup.

## Environment

| Fact | Value |
|------|-------|
| Git version | 2.54.0.windows.1 |
| Git path | `C:\Program Files\Git\cmd\git.exe` (stub) / `C:\Program Files\Git\mingw64\bin\git.exe` (real) |
| Git Bash | `C:\Program Files\Git\bin\bash.exe` |
| gh CLI | 2.70.0 (must auth first) |
| Terminal | Runs through Git Bash (MSYS) — use POSIX syntax |
| Auth status | ❌ Not authenticated yet |

## Core Git Operations

### Initial Setup (first time on a machine)

```bash
git config --global user.name "Your Name"
git config --global user.email "your@email.com"
git config --global init.defaultBranch main
git config --global core.autocrlf true  # Windows: CRLF handling
```

### Clone / Init

```bash
# Clone a repo
git clone https://github.com/owner/repo.git
cd repo

# Or init a new project
git init
git add -A
git commit -m "Initial commit"
```

### Daily Workflow

```bash
# Before starting work — get latest
git fetch origin
git pull origin main --rebase  # rebase keeps history linear

# Create branch
git checkout -b feat/my-feature

# Work (using Hermes file tools)
# ... write_file, patch, read_file ...

# Stage and commit
git add <files>
git commit -m "feat: description

- bullet points of changes
Closes #123"

# Push
git push -u origin HEAD

# Create PR (see github-pr-workflow skill)
```

### Commit Message Convention (Conventional Commits)

```
type(scope): short description (max 72 chars)

Longer explanation. Wrap at 72 chars.

- Bullet points OK
Closes #issue
```

**Types**: `feat`, `fix`, `refactor`, `docs`, `test`, `ci`, `chore`, `perf`, `style`

### Branch Naming

```
feat/description     — new feature
fix/description      — bug fix
refactor/description — code restructuring
docs/description     — documentation
test/description     — adding tests
chore/description    — maintenance
```

## Branch Strategy

### Simple Model (for solo / small projects)

```
main          ← production-ready, protected
  └─ feat/x   ← branch off main, merge back via squash
  └─ fix/y    ← branch off main, merge back via squash
```

### Feature Branch Flow

1. Branch from `main`
2. Work in small, focused commits
3. Push regularly
4. When done: squash-merge back to `main`, delete branch

## Conflict Resolution

When `git pull` or `git merge` produces conflicts:

```bash
# 1. See which files conflict
git status

# 2. Open each conflicted file
# Conflict markers look like:
# <<<<<<< HEAD
# your code
# =======
# their code
# >>>>>>> branch-name

# 3. Resolve manually — keep one, merge both, or rewrite
# Then:
git add <resolved-file>
git commit -m "fix: resolve merge conflict in <file>"

# Alternative: accept one side entirely
git checkout --ours -- path/to/file    # keep ours
git checkout --theirs -- path/to/file  # keep theirs
git add path/to/file
git commit -m "fix: resolve conflict in <file> using ours/theirs"
```

## Stashing

```bash
# Save uncommitted work temporarily
git stash push -m "WIP: working on auth"

# List stashes
git stash list

# Apply and keep stash
git stash apply stash@{0}

# Apply and drop
git stash pop

# Drop a stash
git stash drop stash@{0}
```

## Undoing Things

```bash
# Unstage a file (keep changes)
git reset HEAD -- file.py

# Discard uncommitted changes (DANGER)
git checkout -- file.py

# Amend last commit (if not pushed)
git commit --amend -m "better message"

# Undo last commit but keep changes staged
git reset --soft HEAD~1

# Undo last commit, discard changes (DANGER)
git reset --hard HEAD~1

# Revert a pushed commit safely (creates new commit)
git revert <commit-hash>
```

## Working with gh CLI

```bash
# Check auth status
gh auth status

# If not authenticated:
gh auth login
# or: echo "<token>" | gh auth login --with-token
```

## Windows-Specific Notes

1. **CRLF handling**: `core.autocrlf true` — converts LF→CRLF on checkout, CRLF→LF on commit
2. **Long paths**: Git for Windows supports long paths natively since 2.x
3. **File locking**: Windows file locks can cause `git pull` failures — close editors first
4. **Use POSIX paths in terminal**: `/c/Users/state/...` works, `C:\Users\state\...` also works
5. **Path with spaces**: Always quote paths: `git add "my file.txt"`
6. **Credential helper**: Use `manager-core` on Windows for GUI auth:
   ```bash
   git config --global credential.helper manager-core
   ```
7. **Terminal**: Hermes terminal runs Git Bash/MSYS — use POSIX syntax inside terminal()

## Pitfalls

### Backslash path eaten by bash (CRITICAL)
Hermes terminal runs Git Bash/MSYS, where `\` is an **escape character**, not a path separator. `.\python_embeded\python.exe` becomes `.python_embededpython.exe` because `\p` is eaten.

**Always use forward slashes** in terminal():
```bash
# ❌ WRONG (bash eats backslashes):
.\python_embeded\python.exe

# ✅ CORRECT:
./python_embeded/python.exe
# or
/c/Users/state/project/script.py
```

This applies to ALL commands inside terminal() — `cd`, `./`, file paths, everything. Windows-style backslash paths only work in `mcp_computer_control_run_command` (runs via cmd.exe).

### `setlocal enabledelayedexpansion` in .bat files
When writing `.bat` scripts with loops (`for`) that check `%ERRORLEVEL%`, add `setlocal enabledelayedexpansion` at the top and use `!ERRORLEVEL!` (with `!` not `%`) inside the loop. Without it, `%ERRORLEVEL%` is evaluated once at parse time and never updates inside the loop.

### Large file commits
If `git push` fails, check file size (>100MB blocked by GitHub). Use `.gitignore` or Git LFS.

### Sensitive data committed
`git filter-branch` or `BFG Repo-Cleaner` to scrub history. Change tokens/passwords immediately.

### Line ending mismatch
If CI fails with "inconsistent line endings", check `.gitattributes`:
```
* text=auto
*.sh text eol=lf
*.bat text eol=crlf
```

### Ghost commit
`git push` after `git commit --amend` requires `git push --force-with-lease` (never `--force`).

### GitPython needs GIT_PYTHON_GIT_EXECUTABLE
Python libraries using GitPython (comfy-cli, etc.) fail on Windows because the stub at `cmd\git.exe` (46KB) doesn't resolve. The real binary is at `mingw64\bin\git.exe` (4.4MB). Set:
```bash
setx GIT_PYTHON_GIT_EXECUTABLE "C:\Program Files\Git\mingw64\bin\git.exe"
export GIT_PYTHON_GIT_EXECUTABLE="C:/Program Files/Git/mingw64/bin/git.exe"
```
