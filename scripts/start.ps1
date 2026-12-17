# Akıllı Doküman Analizi v2: son kullanıcı başlatıcısı (F9.2).
# Baslat.bat (masaüstü kısayolu) bunu çağırır. Elle çalıştırmak için (proje kökünde):
#   powershell -ExecutionPolicy Bypass -File scripts\start.ps1
#   powershell -ExecutionPolicy Bypass -File scripts\start.ps1 -Port 8010 -NoBrowser
#
# Sırasıyla:
#   1) backend\.venv var mı?                       yoksa kurulum komutunu yazar, çıkar
#   2) Derlenmiş arayüz (frontend\dist) güncel mi? değilse ve npm varsa derler (~2 sn)
#   3) Ollama çalışıyor mu?                         değilse başlatır; kurulu değilse uyarır
#   4) Uygulama bu portta zaten açık mı?            açıksa yalnız tarayıcıyı açar
#   5) Backend'i bu pencerede başlatır; hazır olunca tarayıcıyı açar
# Ministral 8B'yi, yeniden sıralayıcıyı ve BİLGE'yi (llama-server) backend kendisi açar ve kapatır.
# Durdurmak: bu pencereyi kapat ya da Ctrl+C.

param(
    [int]$Port = 8000,
    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Py = Join-Path $Root "backend\.venv\Scripts\python.exe"
$Dist = Join-Path $Root "frontend\dist"
$Url = "http://127.0.0.1:$Port/"
$Started = [Diagnostics.Stopwatch]::StartNew()

$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

function Write-Step([string]$Text) { Write-Host "  $Text" -ForegroundColor Cyan }
function Write-Warn([string]$Text) { Write-Host "  ! $Text" -ForegroundColor Yellow }
function Stop-WithError([string]$Text) {
    Write-Host "  X $Text" -ForegroundColor Red
    exit 1
}

function Test-Url([string]$Address) {
    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri $Address -TimeoutSec 2
        return $response.StatusCode -eq 200
    } catch {
        return $false
    }
}

function Invoke-Npm([string]$Npm, [string[]]$Arguments, [switch]$Quiet) {
    # PowerShell 5.1'de "Stop" ayarı, npm'in stderr'e yazdığı uyarıları (ör. Vite paket boyutu
    # uyarısı) hata sanıp betiği durdurur. Bu yüzden çağrı süresince "Continue" kullanılır;
    # başarıyı çıkış kodu belirler.
    $previous = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        if ($Quiet) { & $Npm @Arguments 2>&1 | Out-Null }
        else { & $Npm @Arguments 2>&1 | ForEach-Object { Write-Host "    $_" } }
        return $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $previous
    }
}

function Find-Npm {
    $npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if (-not $npm) {
        $candidate = Join-Path $env:ProgramFiles "nodejs\npm.cmd"
        if (Test-Path $candidate) {
            $env:Path = "$(Split-Path $candidate);$env:Path"
            return $candidate
        }
        return $null
    }
    return $npm.Source
}

function Test-DistStale {
    # Arayüz kaynakları ya da Laboratuvar'ın gösterdiği deney tablosu derlemeden yeniyse
    # derleme eskidir.
    $index = Join-Path $Dist "index.html"
    if (-not (Test-Path $index)) { return $true }
    $builtAt = (Get-Item $index).LastWriteTimeUtc
    $sources = @(
        (Join-Path $Root "frontend\index.html"),
        (Join-Path $Root "frontend\package.json"),
        (Join-Path $Root "eval\results\experiments.csv")
    ) | Where-Object { Test-Path $_ } | ForEach-Object { Get-Item $_ }
    $sources += Get-ChildItem -Path (Join-Path $Root "frontend\src") -Recurse -File
    $newer = $sources | Where-Object { $_.LastWriteTimeUtc -gt $builtAt } | Select-Object -First 1
    return $null -ne $newer
}

Write-Host ""
Write-Host "Akıllı Doküman Analizi" -ForegroundColor White
Write-Host ""

# 1) Python ortamı
if (-not (Test-Path $Py)) {
    Stop-WithError ("backend\.venv bulunamadı. Kurulum (README): " +
        "py -3.13 -m venv backend\.venv; backend\.venv\Scripts\pip install -e `"backend[dev]`"")
}

# 2) Derlenmiş arayüz
if (Test-DistStale) {
    $npm = Find-Npm
    if ($npm) {
        Write-Step "Arayüz derleniyor (frontend\dist)..."
        $frontend = Join-Path $Root "frontend"
        if (-not (Test-Path (Join-Path $frontend "node_modules"))) {
            $code = Invoke-Npm $npm @("--prefix", $frontend, "ci", "--no-audit", "--no-fund")
            if ($code -ne 0) { Stop-WithError "npm ci başarısız." }
        }
        $code = Invoke-Npm $npm @("--prefix", $frontend, "run", "build") -Quiet
        if ($code -ne 0) {
            Stop-WithError "Arayüz derlenemedi. Ayrıntı: npm --prefix frontend run build"
        }
    } elseif (Test-Path (Join-Path $Dist "index.html")) {
        Write-Warn "Arayüz kaynakları derlemeden yeni ama Node.js yok; eski derleme kullanılıyor."
    } else {
        Stop-WithError "frontend\dist yok ve Node.js bulunamadı. Bir kez 'npm --prefix frontend run build' çalıştır."
    }
}

# 3) Ollama (.env'deki ADA_OLLAMA_HOST; yoksa varsayılan)
$OllamaHost = "http://127.0.0.1:11434"
$EnvFile = Join-Path $Root ".env"
if (Test-Path $EnvFile) {
    $line = Select-String -Path $EnvFile -Pattern '^\s*ADA_OLLAMA_HOST\s*=\s*(\S+)' | Select-Object -First 1
    if ($line) { $OllamaHost = $line.Matches[0].Groups[1].Value.TrimEnd("/") }
}
if (Test-Url "$OllamaHost/api/version") {
    Write-Step "Ollama çalışıyor."
} else {
    $ollama = Get-Command ollama.exe -ErrorAction SilentlyContinue
    $ollamaPath = if ($ollama) { $ollama.Source } else { Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe" }
    if (Test-Path $ollamaPath) {
        Write-Step "Ollama başlatılıyor..."
        Start-Process -FilePath $ollamaPath -ArgumentList "serve" -WindowStyle Hidden | Out-Null
        $deadline = (Get-Date).AddSeconds(20)
        while (-not (Test-Url "$OllamaHost/api/version") -and (Get-Date) -lt $deadline) {
            Start-Sleep -Milliseconds 300
        }
        if (Test-Url "$OllamaHost/api/version") { Write-Step "Ollama hazır." }
        else { Write-Warn "Ollama 20 sn içinde açılmadı. Uygulama açılır; sohbet için Ollama gerekir." }
    } else {
        Write-Warn "Ollama kurulu değil (https://ollama.com). Uygulama açılır; sohbet için Ollama gerekir."
    }
}

# 4) Zaten açık mı?
if (Test-Url "${Url}api/health") {
    Write-Step "Uygulama zaten açık: $Url"
    if (-not $NoBrowser) { Start-Process $Url }
    exit 0
}
$busy = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($busy) {
    Stop-WithError "Port $Port başka bir program tarafından kullanılıyor (PID $($busy[0].OwningProcess)). -Port ile başka port seç."
}

# 5) Backend: bu pencerede çalışır; pencere kapanınca o da kapanır.
Write-Step "Uygulama başlatılıyor: $Url"
$backend = Start-Process -FilePath $Py -NoNewWindow -PassThru -ArgumentList @(
    "-m", "uvicorn", "--factory", "app.main:create_app",
    "--host", "127.0.0.1", "--port", "$Port",
    "--app-dir", "`"$(Join-Path $Root 'backend')`"",
    "--log-level", "warning"
)
$null = $backend.Handle  # çıkış kodunu sonra okuyabilmek için süreç tutamacını sakla
$deadline = (Get-Date).AddSeconds(60)
while (-not (Test-Url "${Url}api/health")) {
    if ($backend.HasExited) { Stop-WithError "Backend açılırken kapandı (çıkış kodu $($backend.ExitCode)). Yukarıdaki hatayı oku." }
    if ((Get-Date) -gt $deadline) { Stop-WithError "Backend 60 sn içinde hazır olmadı." }
    Start-Sleep -Milliseconds 250
}
$seconds = [math]::Round($Started.Elapsed.TotalSeconds, 1)
Write-Host ""
Write-Host "  Hazır ($seconds sn): $Url" -ForegroundColor Green
Write-Host "  Kapatmak için bu pencereyi kapat ya da Ctrl+C." -ForegroundColor Gray
Write-Host ""
if (-not $NoBrowser) { Start-Process $Url }

$backend.WaitForExit()
exit $backend.ExitCode
