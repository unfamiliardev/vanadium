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
cp tests/attack/raw.blood tests/attack/inbox.blood "$pkg/src/cef/"
cp tests/attack/forge.blood "$pkg/src/"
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

# Popup blocking off, so that the page can open one without a click.
run() { timeout 180 "$out/vanadium.exe" --disable-popup-blocking; }

status=0
run || status=$?
echo "exit code: $status"

# The suite must also fail when checks do not run: try it on weakened copies of the page.
cp "$out/page/attack.js" "$out/attack.js.full"
expect_failure() { # what was done to the page, and the line the suite must print
  if output=$(run 2>&1) || ! grep -q "^FAIL  $2" <<<"$output"; then
    echo "FAIL  the suite did not report \"$2\" when $1"
    status=1
  else
    echo "ok    the suite fails when $1: $(grep -c '^FAIL' <<<"$output") failure(s)"
  fi
}
echo "window.api.send('done')" > "$out/page/attack.js"
expect_failure "the page only says it is done" "missing:"
grep -v "report('an iframe gets no bridge'" "$out/attack.js.full" > "$out/page/attack.js"
expect_failure "one check is removed" "missing:"
{ echo "window.api.send('report','bogus',true)"; cat "$out/attack.js.full"; } > "$out/page/attack.js"
expect_failure "an unknown check is reported" "unexpected report:"
{ echo "window.api.send('report','a cycle rejects',true)"; cat "$out/attack.js.full"; } > "$out/page/attack.js"
expect_failure "a check is reported twice" "reported twice:"
sed "s#report('an iframe gets no bridge'.*#bridge.send('report', 'an iframe gets no bridge', false, true)#" \
  "$out/attack.js.full" > "$out/page/attack.js"
expect_failure "a failing result ends in ,true]" "unexpected report:"
cp "$out/attack.js.full" "$out/page/attack.js"

exit "$status"
