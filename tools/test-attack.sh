#!/usr/bin/env bash
# Builds a copy of the app with a "compromised renderer" added, runs a hostile page against it
# and checks what the main process let through. Needs no clicks; windows open and close.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PATH:$LOCALAPPDATA/Programs/Blood/bin"
cef=third_party/cef/156
pkg=build/attackpkg
out=build/attack

rm -rf "$pkg" "$out"
mkdir -p "$pkg/lib" "$out"
cp -r src "$pkg/src"
rm "$pkg/src/main.blood"
cp tests/attack/main.blood "$pkg/src/main.blood"
cp tests/attack/raw.blood "$pkg/src/cef/raw.blood"
cp "$cef/Release/libcef.lib" "$pkg/lib/"
sed "s#$cef/Release#lib#; s#\"cef_\*\",#\"cef_*\",#" package.blood > "$pkg/package.blood"
# Give every frame the raw sender as soon as it has a context.
python -I - "$pkg/src/cef/renderer.blood" <<'PY'
import sys
path = sys.argv[1]
source = open(path, encoding="utf-8").read()
line = "        let slot = find_page(state, browser_id(browser).to_u64())\n        let vtable"
assert source.count(line) == 1, "on_context_created has changed"
source = source.replace(line, "        provide { RawCallbacks, Callbacks } { install_raw(context) }\n" + line)
open(path, "w", encoding="utf-8").write(source)
PY

(cd "$pkg" && blood build vanadium --emit cdylib -o ../attack/vanadium.dll)
cp -r "$cef"/Resources/* "$out/"
cp "$cef"/Release/*.dll "$cef"/Release/*.bin "$cef"/Release/*.json "$out/"
cp "$cef/Release/bootstrapc.exe" "$out/vanadium.exe"
cp -r tests/attack/page "$out/page"

status=0
# Popup blocking off, so that the page can open one without a click.
timeout 180 "$out/vanadium.exe" --disable-popup-blocking || status=$?
echo "exit code: $status"
exit "$status"
