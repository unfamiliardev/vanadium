#!/usr/bin/env bash
# All the tests: unit tests for the parts that need no CEF, then the IPC attack suite, which
# needs CEF and opens windows. `--unit` runs the unit tests only. Run from anywhere.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PATH:$LOCALAPPDATA/Programs/Blood/bin"
# Their own package: a test binary cannot link the DLL-only symbols the app uses.
rm -rf build/unitpkg
mkdir -p build/unitpkg
cp src/protocol_path.blood src/ipc_message.blood tests/unit/*_tests.blood build/unitpkg/
printf 'Package { name: "unit" }\n' > build/unitpkg/package.blood
(cd build/unitpkg && blood test)
if [ "${1:-}" != "--unit" ]; then bash tools/test-attack.sh; fi
