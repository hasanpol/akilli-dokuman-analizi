# Tüm kalite kontrolleri tek komutta (F0.5). CI yerine geçer.
# Kullanım (proje kökünde):  powershell -ExecutionPolicy Bypass -File scripts\check.ps1
# Bir kontrol başarısız olursa sonraki kontroller yine çalışır, sonunda özet verilir
# ve çıkış kodu 1 olur. Hepsi geçerse çıkış kodu 0.

$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $PSScriptRoot
$Py = Join-Path $Root "backend\.venv\Scripts\python.exe"
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$Results = @()

function Invoke-Check {
    param([string]$Name, [string]$WorkDir, [scriptblock]$Command)
    Write-Host ""
    Write-Host "==> $Name" -ForegroundColor Cyan
    Push-Location $WorkDir
    try {
        & $Command
        $ok = ($LASTEXITCODE -eq 0)
    } finally {
        Pop-Location
    }
    if ($ok) { Write-Host "    OK" -ForegroundColor Green } else { Write-Host "    BAŞARISIZ" -ForegroundColor Red }
    $script:Results += [pscustomobject]@{ Kontrol = $Name; Sonuc = $(if ($ok) { "OK" } else { "BAŞARISIZ" }) }
}

# ---------------- Backend ----------------
if (-not (Test-Path $Py)) {
    Write-Host "backend\.venv bulunamadı. Önce: py -3.13 -m venv backend\.venv; backend\.venv\Scripts\pip install -e `"backend[dev]`"" -ForegroundColor Red
    exit 1
}
Invoke-Check "ruff check (lint)"      $Backend { & $Py -m ruff check . ..\eval }
Invoke-Check "ruff format --check"    $Backend { & $Py -m ruff format --check . ..\eval }
Invoke-Check "mypy (tip kontrolü)"    $Backend { & $Py -m mypy }
# Ollama/BİLGE gerektiren testler burada atlanır; ayrıca: pytest -m ollama
Invoke-Check "pytest"                 $Backend { & $Py -m pytest -q -m "not ollama and not bilge" }

# ---------------- Frontend (F5.1'den sonra) ----------------
if (Test-Path (Join-Path $Frontend "package.json")) {
    Invoke-Check "eslint"             $Frontend { npm run --silent lint }
    Invoke-Check "tsc (tip kontrolü)" $Frontend { npm run --silent typecheck }
    Invoke-Check "vitest"             $Frontend { npm run --silent test -- --run }
    Invoke-Check "vite build"         $Frontend { npm run --silent build }
} else {
    Write-Host ""
    Write-Host "(frontend/package.json yok; frontend kontrolleri F5.1'den sonra çalışır)" -ForegroundColor DarkGray
}

# ---------------- Özet ----------------
Write-Host ""
$Results | Format-Table -AutoSize
if ($Results.Sonuc -contains "BAŞARISIZ") { exit 1 } else { exit 0 }
