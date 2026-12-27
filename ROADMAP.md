# Vanadium roadmap

Electron's architecture and API names, written in Blood, on bundled Chromium (CEF C API).
Blood replaces Node.js as the main process. Windows x86-64 first; Linux and macOS later.

A milestone is done only when its demo has been run and its output seen.

| # | Milestone | Runnable demo | Status |
|---|---|---|---|
| 1 | Toolchain, C callbacks, one CEF window | hello world; a C struct's function pointer calls Blood; a window loads https://camconnecting.cam/, close exits 0 with no leftover processes | in progress |
| 2 | `app` + `BrowserWindow` | a Blood main program opens two windows with options, handles `ready` and `window-all-closed` | not started |
| 3 | Sandboxed renderers + custom protocols | `app://` page served from disk, renderer sandbox confirmed on | not started |
| 4 | `preload`, `contextBridge`, `ipcMain`, `ipcRenderer` | page button round-trips a message to Blood (`send` and `invoke`); page cannot reach anything not exposed | not started |
| 5 | `Menu`, `Tray`, `dialog` | app menu, context menu, tray icon, open/save dialogs | not started |
| 6 | `Notification`, `clipboard`, `shell`, DevTools | one demo app exercising each | not started |
| 7 | CLI: `vanadium new / dev / build` | `new` scaffolds an app, `dev` runs it with reload, `build` emits a runnable folder | not started |
| 8 | Auto updater | a built app updates itself from a local HTTP feed, with signature check | not started |
| 9 | Linux port | milestones 1-8 demos on Linux | not started |
| 10 | macOS port | milestones 1-8 demos on macOS | not started |

## Milestone 1 steps

1. [done] Install Blood and its prerequisites; build and run a hello world.
2. [done] Spike: C calls a Blood `@c_fn` through a function pointer in a `@repr(C)` struct.
3. [done] Spike: the same callback from a thread Blood did not create (CEF calls on its own threads).
4. Download CEF; check struct sizes and field offsets against the headers with `offsetof`.
5. Ref-counted handlers, message loop, window, clean shutdown.

## Platform layout

Shared code holds the API and CEF bindings; OS-specific code lives under `platform/windows/`
(later `platform/linux/`, `platform/macos/`).

## Risks to prove early

- Blood is pre-alpha; Windows support is "experimental".
- CEF callbacks arrive on foreign threads.
- CEF's documented floor is "Win 10+"; nothing confirms build 17763 until we run it.
- Sandbox on Windows (milestone 3): recalled from memory, not yet checked in headers: recent CEF
  wants the app built as a DLL loaded by CEF's `bootstrap.exe`. This would shape the build layout.
