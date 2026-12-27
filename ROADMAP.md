# Vanadium roadmap

Electron's architecture and API names, written in Blood, on bundled Chromium (CEF C API).
Blood replaces Node.js as the main process. Windows x86-64 first; Linux and macOS later.

A milestone is done only when its demo has been run and its output seen.

Current version: **0.2 It's Not Too Late (Don't Sorrow)**. Releases are named after Wolfsheim songs.

| Version | Codename | # | Milestone | Runnable demo | Status |
|---|---|---|---|---|---|
| 0.1 | Find You're Here | 1 | Toolchain, C callbacks, one CEF window | hello world; a C struct's function pointer calls Blood; a window loads https://camconnecting.cam/, close exits 0 with no leftover processes | **done** (2026-12-27) |
| 0.1 | Find You're Here | 2 | `app` + `BrowserWindow` | a Blood main program opens two windows with options, handles `ready` and `window-all-closed` | **done** (both windows closed with X by hand: exit 0, no leftovers) |
| 0.1 | Find You're Here | 3 | Sandboxed renderers + custom protocols | `app://` page served from disk, renderer sandbox confirmed on | **done** |
| 0.2 | It's Not Too Late (Don't Sorrow) | 4 | `preload`, `contextBridge`, `ipcMain`, `ipcRenderer` | page button round-trips a message to Blood (`send` and `invoke`); page cannot reach anything not exposed | **done** (2026-12-27; `tools/test-attack.sh`: 33 passed) |
| 0.3 | Thunderheart | 5 | `Menu`, `Tray`, `dialog` | app menu, context menu, tray icon, open/save dialogs | not started |
| 0.4 | Now I Fall | 6 | `Notification`, `clipboard`, `shell`, DevTools | one demo app exercising each | not started |
| 0.5 | Elias | 7 | CLI: `vanadium new / dev / build` | `new` scaffolds an app, `dev` runs it with reload, `build` emits a runnable folder | not started |
| 0.6 | Closer Still | 8 | Auto updater | a built app updates itself from a local HTTP feed, with signature check | not started |
| 0.7 | A New Starsystem Has Been Explored | 9 | Linux port | milestones 1-8 demos on Linux | not started |
| 0.8 | Once in a Lifetime | 10 | macOS port | milestones 1-8 demos on macOS | not started |
| 0.9 | Find You're Gone | 11 | Hardening and security review | the demos of every milestone pass on a clean machine; review findings fixed; spike true preload isolation (separate JS world through the DevTools protocol) | not started |
| 1.0 | Kein Zurück | 12 | First stable release | build and run a new app from the published release by following the README | not started |

A version ships when all its milestones are done. 0.1 and 0.9 are a pair: Find You're Gone
follows on from Find You're Here, and 1.0 Kein Zurück means no way back.

## Milestone 1 steps

1. [done] Install Blood and its prerequisites; build and run a hello world.
2. [done] Spike: C calls a Blood `@c_fn` through a function pointer in a `@repr(C)` struct.
3. [done] Spike: the same callback from a thread Blood did not create (CEF calls on its own threads).
4. [done] Download CEF; check struct sizes and field offsets against the headers with `offsetof`.
5. [done] Ref-counted handlers, message loop, window, clean shutdown.

## Platform layout

Shared code holds the API and CEF bindings; OS-specific code lives under `platform/windows/`
(later `platform/linux/`, `platform/macos/`).

## Risks to prove early

- Blood is pre-alpha; Windows support is "experimental".
- CEF callbacks arrive on foreign threads.
- Sandbox on Windows (milestone 3): recalled from memory, not yet checked in headers: recent CEF
  wants the app built as a DLL loaded by CEF's `bootstrap.exe`. This would shape the build layout.
