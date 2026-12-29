# Vanadium

Electron rebuilt in Blood (github.com/anomalyco/blood) on CEF's C API. See ROADMAP.md.

## Rules
- Never guess Blood syntax: read `blood guide`, `blood guide ffi`, std source; run `blood check`.
- Verify CEF struct sizes and field offsets against the C headers.
- Prove risky parts with tiny tests first.
- No C shim unless Blood cannot do it; explain why to the user first.
- Compiler bug: make a minimal reproduction and report it.
- Ask before installing tools or downloading the CEF binary.
- Never claim something works without having run it.
- Commit after each working step. Keep this file and ROADMAP.md updated.

## Target
Windows 10 Enterprise LTSC 2019 (1809, build 17763), x86-64, native. i7-4770 (has AVX2).

## Toolchain (installed 2026-12-27)
- Blood 0.0.25 (official zip, `%LOCALAPPDATA%\Programs\Blood`), LLVM 23.1.7 (Scoop),
  VS 2022 Build Tools 17.14, Windows SDK 10.0.26100.
- Shells opened before the install may need Blood added to PATH.

## Build commands
From the repository root:
```
powershell -ExecutionPolicy Bypass -File tools\build.ps1   # -> build\vanadium.exe
.\build\vanadium.exe
bash tools/check-layout.sh                                 # CEF struct layout vs headers
bash tools/test.sh                                         # ALL tests; run before committing IPC changes
bash tools/test.sh --unit                                  # unit tests only (tests/unit)
bash tools/test-attack.sh                                  # hostile page + compromised renderer
```
The build emits `build\vanadium.dll`; `vanadium.exe` is CEF's `bootstrapc.exe`, which loads it.
Spikes: in `spikes/<name>`, `blood check`, `blood build <name>.main -o <name>.exe`.

## Layout
- `src/app.blood` public API (`App`, `BrowserWindow`, events); `src/main.blood` demo (`vanadium.demo`);
  `src/cef/` bindings; `src/platform/windows/` everything OS-specific.
- IPC: `src/cef/renderer.blood` + `bootstrap.blood` (renderer), `src/cef/ipc.blood` (browser process,
  the security boundary), `src/ipc_message.blood` (pure validator, unit tested).
- `tools/gen_cef.py` generates `types.blood`, `cef_types.blood`, `tests/layout/`.
  Add a struct to its `STRUCTS` list, then run `check-layout.sh`. Never edit generated files.

## Decisions
- `app://` is the one custom scheme, registered in every process; `app.serve_directory(folder)`
  serves files (path rules in `src/protocol_path.blood`). No per-request events yet.
- Events are pulled, not subscribed: `match app.next_event()` (user's choice, 2026-12). No `app.on`.
- `WindowOptions.width/height` are the page area (Electron defaults to the outer window).
- CEF 156.0.35+gee5e2fa+chromium-156.0.8078.149, windows64 minimal, in `third_party/cef/156`
  (sha1 637c2ca5b4d0ba851a19dd906517ad4373f8eae6). Fallback if it fails on 1809: LTS 150.
- IPC (user's choices, 2026-12): the preload runs in the page's world. There is **no context
  isolation**: assume a hostile page can call any channel the preload uses, document that, and name
  nothing `contextIsolation`. The bridge goes to `app://` main frames only unless `preload_remote`.
  The sender URL comes from the browser process's frame, never from the message. Any `app://`
  host is trusted alike (seen 2026-12; restricting it is an open choice for the user).
  Limits: see the constants in `src/cef/ipc.blood` and `src/ipc_message.blood`. A closed
  window's queued messages are dropped. A real isolation
  spike is on the roadmap under 0.9.
- No C shim so far. Callbacks are `@c_fn` + `@c_symbol` + `std.ffi.CFn`.

## Blood gotchas (verified here)
- **Compiler bug:** `std.ffi.CStr` as a `@repr(C)` struct field is 16 bytes (tagged enum), yet
  accepted. Use `u64` = `c"...".as_ptr()`. Repro: `spikes/bug-cstr-field`.
  Already reported upstream: github.com/anomalyco/blood/issues/3068 (open).
  Same cause, issue #9960 (open, not reproduced here): `Ptr<CStr>` steps 16 bytes over a
  `char **`. Never use `CStr` in structs, `[CStr]` or `Ptr<CStr>`; use raw pointers.
- Assert `std.mem.size_of` for every C struct.
- `main` cannot list an `extern service` in `needs`; wrap the body in `provide { Svc } { .. }`.
- `@c_fn` callbacks work on threads Blood did not create (tested with `CreateThread`).
- `extern service` / `@c_fn` need `ffi: Ffi { symbols: [...] }`; system libs go in
  `windows: Link { libs: [...] }`.
- Struct param `s: S` crosses to C as `const S *`; `mut s: S` as `S *`.
- A plain `fn` cannot `provide` an `extern service`; give it `needs` and provide at `main` or
  inside a `@c_fn`. An `@indirect` service needs an outer `provide { std.Unsafe }`, nested.
- No globals: keep state in the heap block CEF already hands back as `self`.
- Struct padding holds stale stack bytes; only compare field bytes.

## CEF notes
- Call `cef_api_hash(15600, 0)` before any other CEF function, in every process.
- Every object passed into a callback carries a reference: release it.
- Window uses `CEF_RUNTIME_STYLE_ALLOY` (2) so there is no browser toolbar.
- Sandbox is on. It requires the DLL layout: the app exports `vanadium_main(sandbox)`,
  `src/host_entry.blood` exports `RunConsoleMain`; `sandbox` goes to `execute_process` and
  `initialize`. Verified: renderers run Untrusted in a job object.
- A trap in a DLL export returns 0 silently; `host_entry` reads `blood_last_trap_code` and exits
  101. A trap inside a CEF callback still just returns zero from that callback.
- Profile and `cef.log`: `%LOCALAPPDATA%\Vanadium\<name given to App.start>`.
- `ready` = `on_context_initialized`. `create_browser_sync` then `load_url` on the main frame works.
- Open browsers are kept in the state block (max 64); release in `on_before_close`.
- CEF 156 runs on build 17763 (verified: page loaded, clean exit).
- Closing both demo windows with the X button, by hand: exit 0, no leftover processes (2026-12).
- Calling `cef_run_message_loop` again after quitting it crashes in libcef (0x80000003). To keep
  control in Blood, poll `cef_do_message_loop_work` with a 10 ms `MsgWaitForMultipleObjectsEx`
  (tested: two windows, clean exit, idle main process ~2% of one core).
- `blood test` and plain `.exe` builds of the root package fail to link (`blood_last_trap_code`
  exists only in DLLs). Test pure code in its own package, as `tools/test.sh` does.
- Per-request CEF objects need real reference counts behind a lock. Verified: 310 created, 310 freed.

- On a same-renderer reload `on_browser_created` (same id) comes before the old
  `on_browser_destroyed`, and the old context is released around the new one's creation.
- Process messages replace unpaired UTF-16 surrogates with U+FFFD on the way.
- `window.api` made by `contextBridge` cannot be redeclared: `const api = window.api` is an error.
- Renderer code can log to `cef.log` with `cef_log`; its stdout is not visible.

## Release naming
Every release has a Wolfsheim song title as its codename. Titles only: never put lyrics in the
repository. Versions and milestones are mapped in ROADMAP.md.

- 0.1 Find You're Here
- 0.2 It's Not Too Late (Don't Sorrow)
- 0.3 Thunderheart
- 0.4 Now I Fall
- 0.5 Elias
- 0.6 Closer Still
- 0.7 A New Starsystem Has Been Explored
- 0.8 Once in a Lifetime
- 0.9 Find You're Gone
- 1.0 Kein Zurück

0.1 and 0.9 are a pair (Find You're Gone follows Find You're Here); 1.0 means no way back.
On a release, change `src/version.blood`, `version` in `package.blood`, `CODENAME` and the version badge in `tools/gen_banner.py` (then run it to redraw `docs/banner.svg`; add any new letters to
its small font) and the
"current" mark in README.md, and ROADMAP.md.
