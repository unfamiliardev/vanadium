# Vanadium

## 0.1 Find You're Here

Desktop apps with a main process written in [Blood](https://github.com/anomalyco/blood) instead of Node.js, on a bundled Chromium ([CEF](https://github.com/chromiumembedded/cef)). The goal is Electron's architecture and API names, adapted to Blood.

> [!WARNING]
> **Early work in progress.** Today Vanadium can open windows and load pages, and little else. Everything may change.

> [!CAUTION]
> **Not security reviewed.** The Chromium sandbox is on, but the code around it is new. Do not use this to browse sites you don't trust.

> [!NOTE]
> **This project is vibecoded.** An AI (Claude) writes the code and the docs, and [unfamiliardev](https://github.com/unfamiliardev) tells it what to build. Read the code with that in mind.

![A Vanadium window showing camconnecting.cam](docs/screenshot.png)

## What works

Tested on Windows 10 Enterprise LTSC 2019 (build 17763), x86-64, with Blood 0.0.25 and CEF 156.

- `BrowserWindow` with `width`, `height`, `title` and `resizable`, plus `load_url`. Windows are drawn by the bundled Chromium with no browser toolbar.
- The `ready`, `window-all-closed` and `quit` events, and `app.quit()`.
- Sandboxed renderers: each runs at Untrusted integrity inside a job object.
- `app://` pages served from a folder next to the app with `app.serve_directory`. Requests that try to leave the folder get a 404.
- Closing both windows with **X** shuts CEF down, exits with code 0 and leaves no processes behind.
- CEF calls straight into Blood. The app has no C or C++ code of its own.
- The CEF structs Blood uses are checked against the C headers, size by size and offset by offset.

Nothing else has been tested. Linux and macOS don't work yet.

## What an app looks like

Electron calls you back. Here your program asks for the next event and matches on it, so its state can live in ordinary local variables:

```blood
while true {
    match app.next_event() {
        .Ready => {
            if vanadium.BrowserWindow.new(mut app, .{ width: 1280i32, height: 800i32 }) is .Some(window) {
                window.load_url(app, "https://camconnecting.cam/")
            }
        }
        .WindowAllClosed => app.quit(),
        .Quit => break,
    }
}
```

An app is built as a DLL. `vanadium.exe` is CEF's bootstrap program, which sets up the sandbox and calls the app's `@export("vanadium_main")`.

[src/main.blood](src/main.blood) is the complete program, with two windows. Unlike Electron's default, `width` and `height` set the size of the page area, not including the window frame.

## Build it

### 1. Install the tools

You need:

- **Blood 0.0.25**, from its [install script](https://github.com/anomalyco/blood/blob/v0.0.25/tools/install/install.ps1): `.\install.ps1 -Version 0.0.25`
- **LLVM** (clang and lld-link): `scoop install llvm`
- **Visual Studio 2022 Build Tools** with the C++ workload and a Windows SDK: run [`vs_BuildTools.exe`](https://aka.ms/vs/17/release/vs_BuildTools.exe) with `--add Microsoft.VisualStudio.Workload.VCTools --includeRecommended`
- **Python 3.12 or newer**

### 2. Get CEF

In PowerShell, from the repository root:

```powershell
$name = 'cef_binary_156.0.35+gee5e2fa+chromium-156.0.8078.149_windows64_minimal'
New-Item -ItemType Directory -Force third_party\dl, third_party\cef | Out-Null
curl.exe -fL "https://cef-builds.spotifycdn.com/$($name.Replace('+','%2B')).tar.xz" -o "third_party\dl\$name.tar.xz"

# must print True
(Get-FileHash "third_party\dl\$name.tar.xz" -Algorithm SHA1).Hash -eq '637c2ca5b4d0ba851a19dd906517ad4373f8eae6'

python -I -c "import sys, tarfile; tarfile.open(sys.argv[1]).extractall('third_party/cef', filter='data')" "third_party\dl\$name.tar.xz"
Rename-Item "third_party\cef\$name" 156
```

### 3. Build and run

```powershell
powershell -ExecutionPolicy Bypass -File tools\build.ps1
.\build\vanadium.exe
```

In Git Bash, `bash tools/test.sh` runs the unit tests and `bash tools/check-layout.sh` checks the struct layouts.

## Roadmap

| Version | Codename | What's in it | Status |
|---|---|---|---|
| 0.1 | Find You're Here | Toolchain, CEF window, `app` and `BrowserWindow`, sandbox, `app://` | Done |
| 0.2 | It's Not Too Late (Don't Sorrow) | `preload`, `contextBridge`, `ipcMain`, `ipcRenderer` | Next |
| 0.3 | Thunderheart | `Menu`, `Tray`, `dialog` | Planned |
| 0.4 | Now I Fall | `Notification`, `clipboard`, `shell`, DevTools | Planned |
| 0.5 | Elias | `vanadium new`, `dev` and `build` commands | Planned |
| 0.6 | Closer Still | Auto updater | Planned |
| 0.7 | A New Starsystem Has Been Explored | Linux | Planned |
| 0.8 | Once in a Lifetime | macOS | Planned |
| 0.9 | Find You're Gone | Hardening and security review | Planned |
| 1.0 | Kein Zurück | First stable release | Planned |

Each milestone ends with a demo you can run. Details are in [ROADMAP.md](ROADMAP.md).

## Codenames

Every release is named after a song by Wolfsheim.

| Version | Codename |
|---|---|
| 0.1 | **Find You're Here** (current) |
| 0.2 | It's Not Too Late (Don't Sorrow) |
| 0.3 | Thunderheart |
| 0.4 | Now I Fall |
| 0.5 | Elias |
| 0.6 | Closer Still |
| 0.7 | A New Starsystem Has Been Explored |
| 0.8 | Once in a Lifetime |
| 0.9 | Find You're Gone |
| 1.0 | Kein Zurück |

0.1 and 0.9 are a pair: *Find You're Gone* follows on from *Find You're Here*. After that comes 1.0, *Kein Zurück*: no way back.

## License

[MIT](LICENSE). CEF, Chromium and Blood are not part of this repository and have their own licenses.
