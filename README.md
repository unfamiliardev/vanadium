<div align="center">

<img src="docs/banner.svg" alt="Vanadium 0.1, Find You're Here" width="100%">

<h3>Desktop apps with <a href="https://github.com/anomalyco/blood">Blood</a> in place of Node.js, on a bundled Chromium</h3>

<p>
  <a href="#codenames-and-roadmap"><img src="https://img.shields.io/badge/version-0.1-c8172a?style=flat-square" alt="Version 0.1"></a>
  <a href="#build-it"><img src="https://img.shields.io/badge/platform-Windows%20x64-2ea8a0?style=flat-square" alt="Windows x64"></a>
  <a href="https://github.com/anomalyco/blood"><img src="https://img.shields.io/badge/Blood-0.0.25-a3324a?style=flat-square" alt="Blood 0.0.25"></a>
  <a href="https://github.com/chromiumembedded/cef"><img src="https://img.shields.io/badge/CEF-156-4a7bd0?style=flat-square" alt="CEF 156"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-6b7280?style=flat-square" alt="MIT license"></a>
</p>

<p>
  <a href="#what-works">What works</a> •
  <a href="#what-an-app-looks-like">Example</a> •
  <a href="#build-it">Build</a> •
  <a href="#codenames-and-roadmap">Roadmap</a>
</p>

<img src="docs/screenshot.png" alt="A Vanadium window showing camconnecting.cam" width="80%">

</div>

> [!WARNING]
> **Early work in progress, not security reviewed.** Everything may change. The Chromium sandbox is on, but don't use this to browse sites you don't trust.

**This project is vibecoded.** An AI (Claude) writes the code and the docs, and [unfamiliardev](https://github.com/unfamiliardev) tells it what to build. Read the code with that in mind.

The goal is Electron's architecture and API names, adapted to Blood.

## What works

| | Feature | |
|:-:|---|---|
| 🪟 | **Windows** | `BrowserWindow` with `width`, `height`, `title`, `resizable` and `load_url`, with no browser toolbar |
| 🔁 | **Events** | `ready`, `window-all-closed`, `quit` and `app.quit()` |
| 🔒 | **Sandbox** | Renderers run at Untrusted integrity inside a job object |
| 📁 | **`app://`** | Pages served from a folder with `app.serve_directory`; requests that try to leave it get a 404 |
| 🧹 | **Clean exit** | Closing both windows exits with code 0 and leaves no processes behind |
| 🩸 | **All Blood** | CEF calls straight into Blood, with no C or C++ in the app |
| 📐 | **Checked layouts** | CEF structs match the C headers, size by size and offset by offset |

Tested on Windows 10 Enterprise LTSC 2019 (build 17763), x86-64. Nothing else has been tested, and Linux and macOS don't work yet.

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

[`src/main.blood`](src/main.blood) is the complete program, with two windows.

<details>
<summary><b>How it differs from Electron</b></summary>
<br>

- You `match` on `app.next_event()` instead of using `app.on`.
- An app is built as a DLL. `vanadium.exe` is CEF's bootstrap program, which sets up the sandbox and calls the app's `@export("vanadium_main")`.
- `width` and `height` set the size of the page area, not including the window frame.

</details>

## Build it

With the tools installed and CEF downloaded:

```powershell
powershell -ExecutionPolicy Bypass -File tools\build.ps1
.\build\vanadium.exe
```

<details>
<summary><b>First time: install the tools</b></summary>
<br>

- **Blood 0.0.25**, from its [install script](https://github.com/anomalyco/blood/blob/v0.0.25/tools/install/install.ps1): `.\install.ps1 -Version 0.0.25`
- **LLVM** (clang and lld-link): `scoop install llvm`
- **Visual Studio 2022 Build Tools** with the C++ workload and a Windows SDK: run [`vs_BuildTools.exe`](https://aka.ms/vs/17/release/vs_BuildTools.exe) with `--add Microsoft.VisualStudio.Workload.VCTools --includeRecommended`
- **Python 3.12 or newer**

</details>

<details>
<summary><b>First time: download CEF</b></summary>
<br>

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

</details>

<details>
<summary><b>Run the checks</b></summary>
<br>

In Git Bash, `bash tools/test.sh` runs the unit tests and `bash tools/check-layout.sh` checks the struct layouts.

</details>

## Codenames and roadmap

Every release is named after a song by Wolfsheim.

| Version | Codename | What's in it | Status |
|---|---|---|---|
| **0.1** | **Find You're Here** | Toolchain, CEF window, `app` and `BrowserWindow`, sandbox, `app://` | ✅ Done |
| 0.2 | It's Not Too Late (Don't Sorrow) | `preload`, `contextBridge`, `ipcMain`, `ipcRenderer` | ⏭️ Next |
| 0.3 | Thunderheart | `Menu`, `Tray`, `dialog` | Planned |
| 0.4 | Now I Fall | `Notification`, `clipboard`, `shell`, DevTools | Planned |
| 0.5 | Elias | `vanadium new`, `dev` and `build` commands | Planned |
| 0.6 | Closer Still | Auto updater | Planned |
| 0.7 | A New Starsystem Has Been Explored | Linux | Planned |
| 0.8 | Once in a Lifetime | macOS | Planned |
| 0.9 | Find You're Gone | Hardening and security review | Planned |
| 1.0 | Kein Zurück | First stable release | Planned |

0.1 and 0.9 are a pair: *Find You're Gone* follows on from *Find You're Here*. After that comes 1.0, *Kein Zurück*: no way back.

Each milestone ends with a demo you can run. Details are in [ROADMAP.md](ROADMAP.md).

## License

[MIT](LICENSE). CEF, Chromium and Blood are not part of this repository and have their own licenses.
