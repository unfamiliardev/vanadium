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

## Build commands
None yet: the toolchain is not installed.

## Decisions
- Blood v0.0.25 from the official Windows release zip (no WSL bootstrap needed). Proposed, not installed.
- CEF 156.0.35+gee5e2fa+chromium-156.0.8078.149, windows64 minimal. Proposed, not downloaded.
  sha1 637c2ca5b4d0ba851a19dd906517ad4373f8eae6. Fallback if it fails on 1809: LTS 150.

## Blood notes (from docs and source, NOT yet run here)
- Guide: `docs/guide/ffi.md` in the Blood repo, or `blood guide ffi`.
- C function pointer in a struct: `std.ffi.CFn<F>` in a `@repr(C)` record; get the address of a
  `@c_fn("name")` function with `@c_symbol("name")` in an `extern service`. `CFn.null` for empty slots.
- `Option<T>` cannot cross inside a C record.
- `extern service` / `@c_fn` need `ffi: Ffi { symbols: [...] }` in the package manifest.
- Windows links through `clang.exe` 16+ and `lld-link.exe`.
