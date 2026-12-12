# Backend geliştirme sunucusu (F4.6): uvicorn, kod değişince otomatik yeniden yükleme.
# Kullanım (proje kökünde):
#   powershell -ExecutionPolicy Bypass -File scripts\dev-backend.ps1            port 8000
#   powershell -ExecutionPolicy Bypass -File scripts\dev-backend.ps1 -Port 8010 -NoReload
# Belge (OpenAPI, deneme yapılabilir): http://127.0.0.1:8000/docs
# Durdurmak için: Ctrl+C
# Veri klasörü .env'deki ADA_DATA_DIR'den (yoksa <kök>\data) okunur.

param(
    [int]$Port = 8000,
    [switch]$NoReload
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Py = Join-Path $Root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $Py)) {
    Write-Host "backend\.venv bulunamadı. Önce: py -3.13 -m venv backend\.venv; backend\.venv\Scripts\pip install -e `"backend[dev]`"" -ForegroundColor Red
    exit 1
}

# Türkçe karakterli günlük satırları konsolda bozulmasın.
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$UvicornArgs = @(
    "-m", "uvicorn", "--factory", "app.main:create_app",
    "--host", "127.0.0.1", "--port", "$Port",
    "--app-dir", (Join-Path $Root "backend")
)
if (-not $NoReload) {
    $UvicornArgs += @("--reload", "--reload-dir", (Join-Path $Root "backend\app"))
}

Write-Host "Backend: http://127.0.0.1:$Port   Belge: http://127.0.0.1:$Port/docs" -ForegroundColor Cyan
& $Py @UvicornArgs
exit $LASTEXITCODE
