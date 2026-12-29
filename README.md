<div align="center">

<img src="docs/banner.svg" alt="Vanadium 0.2, It's Not Too Late (Don't Sorrow)" width="100%">

<h3>Desktop apps with <a href="https://github.com/anomalyco/blood">Blood</a> in place of Node.js, on a bundled Chromium</h3>

<p>
  <a href="#codenames-and-roadmap"><img src="docs/badges/version.svg" alt="Version 0.2"></a>
  <a href="#build-it"><img src="docs/badges/platform.svg" alt="Windows x64"></a>
  <a href="https://github.com/anomalyco/blood"><img src="docs/badges/blood.svg" alt="Blood 0.0.25"></a>
  <a href="https://github.com/chromiumembedded/cef"><img src="docs/badges/cef.svg" alt="CEF 156"></a>
  <a href="LICENSE"><img src="docs/badges/license.svg" alt="MIT license"></a>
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
| 💬 | **IPC** | `preload`, `contextBridge.exposeInMainWorld`, `ipcRenderer.send` and `invoke`; the main process checks everything it receives |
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
        .Invoke(call) => {
            if call.channel == "greet" {
                let _ = call.reply(app, std.json.encode("Hello from Blood"))
            } else {
                let _ = call.fail(app, "no handler for this call")
            }
        }
        .Message(_) => {}
        .WindowAllClosed => app.quit(),
        .Quit => break,
    }
}
```

The page reaches Blood only through what a preload script exposes, written as in Electron:

```js
// preload.js, named in the window's `preload` option
const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('vanadium', {
  greet: () => ipcRenderer.invoke('greet'),
})
```

[`src/main.blood`](src/main.blood) is the complete program, with two windows and a button that asks Blood for a greeting.

## IPC and trust

> [!IMPORTANT]
> **There is no context isolation.** The preload script runs in the page's own JavaScript world. A hostile page can call **any channel your preload uses**, with any arguments, and can tamper with built-ins your preload relies on. Write every handler as if the page itself were calling it.

- The host in `app://` is **not** a security boundary: every host serves the same folder, and a page on any of them gets the bridge.
- Only `app://` pages get the bridge, unless a window sets `preload_remote`. Frames and popups never get it.
- The main process assumes the renderer is compromised. The sender's address comes from the browser process, never from the message.
- A channel is at most 200 UTF-16 units, the arguments at most 1,048,576, nested at most 64 deep. A sender's address is at most 65,536; a reply or error at most 16 MiB.
- The waiting messages hold at most 8 MiB together, and closing a window discards those it sent.
- At most 1024 messages wait for your program and 256 calls wait for a reply. Anything over is refused and counted in `app.dropped_messages()`, so a fast burst of `send` can lose messages. Electron would not.
- Every `Invoke` needs a `reply` or a `fail`, or its place stays taken until the window closes.
- Values cross as JSON, so what JSON cannot carry (functions, `BigInt`, cycles) is rejected or lost.

<details>
<summary><b>How it differs from Electron</b></summary>
<br>

- You `match` on `app.next_event()` instead of using `app.on`, `ipcMain.on` or `ipcMain.handle`.
- Preload scripts are not isolated from the page (see IPC and trust).
- There is no `webContents.send`, `ipcRenderer.on` or `sendSync` yet.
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

In Git Bash, `bash tools/test.sh` runs all the tests and `bash tools/check-layout.sh` checks the struct layouts. The tests are the unit tests (alone: `tools/test.sh --unit`) and then `tools/test-attack.sh`, which runs a hostile page, plus a renderer modified to send malformed messages, against the main process; it opens windows and closes them by itself.

</details>

## Codenames and roadmap

Every release is named after a song by Wolfsheim.

| Version | Codename | What's in it | Status |
|---|---|---|---|
| 0.1 | Find You're Here | Toolchain, CEF window, `app` and `BrowserWindow`, sandbox, `app://` | ✅ Done |
| **0.2** | **It's Not Too Late (Don't Sorrow)** | `preload`, `contextBridge`, `ipcMain`, `ipcRenderer` | ✅ Done |
| 0.3 | Thunderheart | `Menu`, `Tray`, `dialog` | ⏭️ Next |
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
