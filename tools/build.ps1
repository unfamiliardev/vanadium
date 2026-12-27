# Builds build\vanadium.dll and puts CEF's runtime files beside it. vanadium.exe is CEF's
# bootstrap executable, which sets up the sandbox and loads the DLL of the same name.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
$env:Path = "$env:LOCALAPPDATA\Programs\Blood\bin;$env:Path"
$cef = 'third_party\cef\156'
New-Item -ItemType Directory -Force build | Out-Null
Copy-Item "$cef\Resources\*" build -Recurse -Force
Copy-Item demo build -Recurse -Force
# 1 MiB of a known pattern, for the demo page to check large responses.
[IO.File]::WriteAllBytes("$PWD\build\demo\big.bin", [byte[]](0..1048575 | ForEach-Object { $_ % 251 }))
Copy-Item "$cef\Release\*.dll", "$cef\Release\*.bin", "$cef\Release\*.json" build -Force
blood build vanadium --emit cdylib -o build\vanadium.dll
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Copy-Item "$cef\Release\bootstrapc.exe" build\vanadium.exe -Force
