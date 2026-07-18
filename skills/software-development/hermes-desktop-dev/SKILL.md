---
name: hermes-desktop-dev
description: "Add, modify, or debug features in the Hermes Desktop Electron app — main process, preload bridge, renderer store, settings UI, and i18n."
version: 1.0.0
author: agent
platforms: [windows, macos, linux]
created_by: agent
category: software-development
---

# Hermes Desktop Development

Hermes Desktop is an Electron app at `apps/desktop/` under the Hermes Agent repo (`~/.hermes/hermes-agent/apps/desktop/`). Adding a feature touches five layers in a strict order (main process → preload → types → store → UI → i18n). Doing them in the wrong order causes import/type errors.

## Project Layout

```
apps/desktop/
├── electron/
│   ├── main.cjs           # Electron main process (~250KB, all app logic)
│   ├── preload.cjs         # contextBridge — exposes IPC to renderer
│   └── update-remote.cjs   # Update URL helpers (extracted from main.cjs)
├── src/
│   ├── global.d.ts         # Shared TypeScript types + bridge interface
│   ├── store/updates.ts    # Nanostores atoms + IPC functions
│   ├── app/settings/       # Settings UI (React)
│   │   ├── about-settings.tsx
│   │   ├── config-settings.tsx
│   │   └── primitives.tsx
│   └── i18n/en.ts          # English translations (add keys here)
├── package.json
└── tsconfig.json
```

## Layer-by-Layer Pattern

### 1. Main Process (`electron/main.cjs`)
- **Module-level state**: declare `let` variables near the config paths (~L310–340). No classes or singletons.
- **Config persistence**: use `readDesktopUpdateConfig()` / `writeDesktopUpdateConfig()` to persist in `updates.json` under `app.getPath('userData')`.
- **Caching**: store latest IPC results in module-level vars so sync handlers (like `before-quit`) can read them without async calls.
- **Event handlers**: `app.on('before-quit', ...)` for shutdown logic. Use `void asyncFn().catch(...)` because Electron doesn't await async event handlers.
- **IPC handlers**: `ipcMain.handle('hermes:updates:<action>', async (_event, ...args) => ...)` after all existing handlers (~L6110+).

**Gotcha**: `before-quit` fires synchronously. The handler IS async in Node (returns a Promise) but Electron doesn't await it. For fire-and-forget flows (spawn detached updater + `app.quit()`) this is fine. For in-process work, ensure it's fast.

### 2. Preload Bridge (`electron/preload.cjs`)
- Add the IPC call under the relevant namespace object.
- Pattern: `namespace: { action: args => ipcRenderer.invoke('hermes:namespace:action', args) }`
- For namespaced sub-features: `updates.autoApply.get` → `ipcRenderer.invoke('hermes:updates:auto-apply:get')`

### 3. Type Definitions (`src/global.d.ts`)
- The bridge interface is declared as `window.hermesDesktop` in the global namespace (~L85–125).
- Add new method signatures matching the preload bridge shape exactly.
- Also add any new data types (interfaces) needed by the feature.

### 4. Renderer Store (`src/store/updates.ts`)
- Uses **nanostores** atoms — `import { atom } from 'nanostores'`.
- Declare `export const $atomName = atom<Type>(defaultValue)`.
- Add async export functions that call `window.hermesDesktop?.updates?.<action>()` and update the atom.

**Pattern for IPC wrappers:**
```ts
export async function loadMySetting(): Promise<boolean> {
  const bridge = window.hermesDesktop?.updates?.myAction
  if (!bridge) return false
  try {
    const result = await bridge.get()
    $myAtom.set(result)
    return result
  } catch { return false }
}
```

### 5. Settings UI (`src/app/settings/about-settings.tsx`)
- Import `Switch` from `@/components/ui/switch`
- Import `ListRow` from `./primitives`
- Use `useStore($atomName)` to reactively read atom state
- Wire `load*` in a `useEffect(() => { void loadFn() }, [])` on mount
- Use `ListRow` with `action={<Switch checked={...} onCheckedChange={...} />}` for boolean toggles

### 6. i18n (`src/i18n/en.ts`)
- New keys go under the `settings.about` object (~L390–405)
- Add matching keys in `src/i18n/ja.ts` and other locale files if present

## Verification

```bash
cd apps/desktop
npx tsc --noEmit       # TypeScript check (no bundled linter for .cjs)
npm run build           # Full build (vite + Electron) — run from apps/desktop/
```

## i18n Keys (English Defaults)

When adding a new toggle or label to the settings UI, add keys in `src/i18n/en.ts` under the `settings.about` object (~L390–405). Key style — camelCase, descriptive:

```ts
updateOnQuit: 'Apply updates before quitting',
updateOnQuitDesc: 'When updates are available, auto-apply them before the app shuts down.',
```

Then reference in the component as `const a = t.settings.about; a.updateOnQuit`. Add matching keys in `src/i18n/ja.ts` and other locale files.

## Pitfalls

- **Electron's `before-quit` is NOT awaited.** Any async work started there must be fire-and-forget or handle its own lifecycle. The app may fully exit before the async work completes.
- **`before-quit` re-entry guard**: When `before-quit` fires `applyUpdates()` which itself calls `app.quit()`, the event fires again. Wrap the apply call with a module-level flag (`let updateInFlight = false`) that prevents re-entry:
  ```js
  if (updateInFlight) throw new Error('Update already in progress')
  updateInFlight = true
  // ... spawn updater + app.quit() ...
  // (reset in finally block, or don't — if the process exits, it doesn't matter)
  ```
- **`before-quit` return-early pattern**: When auto-apply fires, `return` immediately to skip the normal teardown (backend kill, PTY cleanup, log flush). The apply function handles teardown itself via `releaseBackendLockForUpdate()`.
- **`writeDesktopUpdateConfig` uses `writeFileAtomic`** (temp + rename). Do NOT overwrite it — always spread the existing config: `writeDesktopUpdateConfig({ ...readDesktopUpdateConfig(), newField: value })`.
- **TypeScript in main.cjs/preload.cjs**: these are `.cjs` (CommonJS) files and have NO type checking. Mismatches between IPC handler names and preload bridge names only surface at runtime.
- **Nanostores atoms are NOT async.** The atom itself is synchronous; all async work happens in the exported functions that call the bridge, then `.set()` the atom.
- **IPC handler naming convention**: `hermes:domain:action` — all lowercase, colon-separated. Match exactly in preload, main, and types.
- **Electron restart flow**: When the main process calls `app.quit()` from an async handler spawned in `before-quit`, queued async tasks may not complete. For update flows, the staged updater is spawned `detached: true` + `child.unref()` so it outlives the main process.

## Reference Files

- `references/auto-apply-on-quit.md` — Full before-quit auto-update pattern: every file change, IPC design, config persistence, and shutdown routing. Adapt this for any feature that needs to run work before the app exits.
