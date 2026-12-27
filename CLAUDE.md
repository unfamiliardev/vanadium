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
In a package folder (e.g. `spikes/hello`, `spikes/callback`):
```
blood check
blood build hello.main -o hello.exe
blood test
```

## Decisions
- CEF 156.0.35+gee5e2fa+chromium-156.0.8078.149, windows64 minimal, in `third_party/cef/156`
  (sha1 637c2ca5b4d0ba851a19dd906517ad4373f8eae6). Fallback if it fails on 1809: LTS 150.
- No C shim so far. Callbacks are `@c_fn` + `@c_symbol` + `std.ffi.CFn`.

## Blood gotchas (verified here)
- **Compiler bug:** `std.ffi.CStr` as a `@repr(C)` struct field is 16 bytes (tagged enum), yet
  accepted. Use `u64` = `c"...".as_ptr()`. Repro: `spikes/bug-cstr-field`.
  Already reported upstream: github.com/anomalyco/blood/issues/3068 (open).
- Assert `std.mem.size_of` for every C struct.
- `main` cannot list an `extern service` in `needs`; wrap the body in `provide { Svc } { .. }`.
- `@c_fn` callbacks work on threads Blood did not create (tested with `CreateThread`).
- `extern service` / `@c_fn` need `ffi: Ffi { symbols: [...] }`; system libs go in
  `windows: Link { libs: [...] }`.
- Struct param `s: S` crosses to C as `const S *`; `mut s: S` as `S *`.
