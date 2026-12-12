# Çalışma verisini yedekler (F9.2, PLAN R13).
# Kullanım (proje kökünde):
#   powershell -ExecutionPolicy Bypass -File scripts\backup-data.ps1
#   powershell -ExecutionPolicy Bypass -File scripts\backup-data.ps1 -Destination D:\Yedek
#
# Ne yedeklenir: veri klasörünün tamamı (.env'deki ADA_DATA_DIR; yoksa <kök>\data):
#   app.db (sohbetler, doküman bilgileri), chroma\ (vektörler), documents\ (PDF kopyaları), logs\
# Nereye: <kök>\backups\ada-data-YYYYMMDD-HHMMSS.zip (git dışı) ya da -Destination.
#
# Uygulama açıkken veritabanı yazılıyor olabilir; yarım kopya almamak için önce uygulamayı
# kapat (Baslat penceresini kapat). Yine de almak için: -Force
#
# Geri yükleme: uygulamayı kapat, veri klasörünü yeniden adlandır (ör. data-eski),
# zip'i aynı adla (data) açıp uygulamayı başlat.

param(
    [string]$Destination = "",
    [int]$Port = 8000,
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Py = Join-Path $Root "backend\.venv\Scripts\python.exe"
if (-not $Destination) { $Destination = Join-Path $Root "backups" }
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# Veri klasörünü uygulamanın kendi ayarından öğren (.env ve göreli yol kuralı dahil).
if (Test-Path $Py) {
    $env:PYTHONIOENCODING = "utf-8"
    $DataDir = & $Py -c "import sys; sys.path.insert(0, r'$Root\backend'); from app.core.config import get_settings; print(get_settings().data_dir)"
    if ($LASTEXITCODE -ne 0) { Write-Host "Ayarlar okunamadı." -ForegroundColor Red; exit 1 }
} else {
    $DataDir = Join-Path $Root "data"
}
$DataDir = "$DataDir".Trim()

if (-not (Test-Path $DataDir) -or -not (Get-ChildItem $DataDir -Force | Select-Object -First 1)) {
    Write-Host "Veri klasörü boş ya da yok: $DataDir" -ForegroundColor Yellow
    exit 1
}

$running = $false
try {
    $running = (Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:$Port/api/health" -TimeoutSec 2).StatusCode -eq 200
} catch { }
if ($running -and -not $Force) {
    Write-Host "Uygulama açık (port $Port). Önce Baslat penceresini kapat ya da -Force ile çalıştır." -ForegroundColor Yellow
    exit 2
}

New-Item -ItemType Directory -Force $Destination | Out-Null
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$zip = Join-Path $Destination "ada-data-$stamp.zip"
$files = Get-ChildItem $DataDir -Recurse -File -Force
$bytes = ($files | Measure-Object -Property Length -Sum).Sum

Write-Host "Yedekleniyor: $DataDir ($($files.Count) dosya, $([math]::Round($bytes / 1MB, 1)) MB)"
Compress-Archive -Path (Join-Path $DataDir "*") -DestinationPath $zip -CompressionLevel Optimal
$size = [math]::Round((Get-Item $zip).Length / 1MB, 1)
Write-Host "Hazır: $zip ($size MB)" -ForegroundColor Green
