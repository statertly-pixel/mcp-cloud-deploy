# Auto-Apply Updates Before Quit — Full Implementation

This reference documents every file change needed to add a persisted toggle "apply pending updates before shutting down" to the Hermes Desktop app.

## Feature Overview

- Config key: `autoApplyOnQuit` (boolean) stored in `updates.json`
- IPC channel: `hermes:updates:auto-apply:get` / `hermes:updates:auto-apply:set`
- Store atom: `$autoApplyOnQuit` (nanostores)
- UI: Switch toggle in Settings → About
- Main process: `before-quit` handler checks cached update status + config flag

## Files Changed

| File | Change |
|------|--------|
| `electron/main.cjs` | Added `_cachedUpdateCheckResult` var; expanded config read/write to include `autoApplyOnQuit`; cached check result in IPC handler; added IPC handlers for get/set; added auto-apply check at top of `before-quit` |
| `electron/preload.cjs` | Added `updates.autoApply: { get, set }` to bridge |
| `src/global.d.ts` | Added `autoApply: { get, set }` to bridge interface |
| `src/store/updates.ts` | Added `$autoApplyOnQuit` atom, `loadAutoApplyOnQuit()`, `setAutoApplyOnQuit()` |
| `src/app/settings/about-settings.tsx` | Added Switch + ListRow for toggle; mount-load via useEffect |
| `src/i18n/en.ts` | Added `updateOnQuit`, `updateOnQuitDesc` keys |

## Key Design Decisions

1. **Cached check result**: `_cachedUpdateCheckResult` stores the latest `checkUpdates()` output so `before-quit` doesn't need to `git fetch` during shutdown. Only the last manual check matters — if a check never ran, `before-quit` falls through to normal teardown.

2. **Fire-and-forget in before-quit**: The `app.on('before-quit')` handler is NOT awaited. On Windows, `applyUpdates()` spawns the staged updater (`hermes-setup.exe --update`) as a detached child that outlives the Electron process. On POSIX with no staged updater, a manual command is surfaced instead.

3. **Config merge, not replace**: `writeDesktopUpdateConfig({ ...readDesktopUpdateConfig(), autoApplyOnQuit: true })` preserves existing fields (like `branch`). Never overwrite the whole file.

4. **Bridge guard**: Every IPC wrapper in the store checks `window.hermesDesktop?.updates?.autoApply` before calling — the bridge may not be available in test environments or during first paint.
