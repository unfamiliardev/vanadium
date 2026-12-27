#!/usr/bin/env bash
# Compares the Blood CEF structs with the CEF headers, field by field.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$LOCALAPPDATA/Programs/Blood/bin:$PATH:$USERPROFILE/scoop/apps/llvm/current/bin"
mkdir -p build
python -I tools/gen_cef.py
# The dumper is its own package: an .exe cannot link the DLL-only symbols the app uses.
rm -rf build/layoutpkg
mkdir -p build/layoutpkg
cp src/cef/types.blood src/platform/windows/cef_types.blood tests/layout/layout.blood build/layoutpkg/
printf 'Package { name: "layout", ffi: Ffi { symbols: ["RtlMoveMemory"] } }\n' > build/layoutpkg/package.blood
(cd build/layoutpkg && blood build vanadium.layout.main -o ../layout_blood.exe)
clang -Wall -I third_party/cef/156 -DCEF_API_VERSION=15600 tests/layout/layout.c -o build/layout_c.exe
build/layout_blood.exe | tr -d '\r' > build/blood.txt
build/layout_c.exe | tr -d '\r' > build/c.txt
diff build/blood.txt build/c.txt
echo "layout OK: $(wc -l < build/c.txt) sizes and offsets match"
