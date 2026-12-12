# Yerel arayüzü başlatır. Durdurmak için Ctrl+C.
$ErrorActionPreference = "Stop"
$frontend = Join-Path (Split-Path -Parent $PSScriptRoot) "frontend"
$npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
if (-not $npm) {
    $nodeDir = Join-Path $env:ProgramFiles "nodejs"
    $env:Path = "$nodeDir;$env:Path"
    $npm = Get-Command npm.cmd
}
Push-Location $frontend
try {
    & $npm.Source run dev
    $code = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $code
