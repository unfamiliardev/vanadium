# Builds build\vanadium.exe and puts CEF's runtime files beside it.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
$env:Path = "$env:LOCALAPPDATA\Programs\Blood\bin;$env:Path"
$cef = 'third_party\cef\156'
New-Item -ItemType Directory -Force build | Out-Null
Copy-Item "$cef\Resources\*" build -Recurse -Force
Copy-Item "$cef\Release\*.dll", "$cef\Release\*.bin", "$cef\Release\*.json" build -Force
blood build vanadium.demo.main -o build\vanadium.exe
exit $LASTEXITCODE
