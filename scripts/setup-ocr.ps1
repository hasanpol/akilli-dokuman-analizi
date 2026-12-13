# OCR dil dosyalarını kurar (F10.1, PLAN K-31).
# Kullanım (proje kökünde):  powershell -ExecutionPolicy Bypass -File scripts\setup-ocr.ps1
#
# Taranmış PDF ve görüntülerdeki yazı, PyMuPDF'in içinde gelen Tesseract ile okunur (OCR).
# Ayrı bir program kurmak gerekmez; yalnızca dil dosyaları (Türkçe + İngilizce, ~22 MB) gerekir.
# Dosyalar sabit bir sürümden (tessdata_best 4.1.0) indirilir ve SHA-256 ile doğrulanır.
#
# Klasör neden C:\AI\tessdata: Tesseract Windows'ta adında Türkçe harf (ör. "Ö") olan
# klasörleri açamıyor. Kullanıcı klasörü bu yüzden kullanılmaz; yol ASCII olmalıdır.
# Başka bir klasör istenirse: -Target D:\ocr\tessdata  ve  .env'de ADA_TESSDATA_DIR=...

param([string]$Target = "C:\AI\tessdata")

$ErrorActionPreference = "Stop"
$Version = "4.1.0"
$Files = [ordered]@{
    "tur.traineddata" = "e0c3338dc17503dc7d335a507c9ae01b2b46cfd07561171e1e1ac55d85e8e438"
    "eng.traineddata" = "8280aed0782fe27257a68ea10fe7ef324ca0f8d85bd2fd145d1c2b560bcb66ba"
}

if ($Target -cmatch '[^\x00-\x7F]') {
    Write-Host "Klasör yolunda Türkçe ya da ASCII dışı harf var: $Target" -ForegroundColor Red
    Write-Host "Tesseract bu yolu açamaz. Örneğin C:\AI\tessdata kullan." -ForegroundColor Red
    exit 1
}
New-Item -ItemType Directory -Force $Target | Out-Null

foreach ($name in $Files.Keys) {
    $path = Join-Path $Target $name
    $expected = $Files[$name]
    if ((Test-Path $path) -and ((Get-FileHash $path -Algorithm SHA256).Hash.ToLower() -eq $expected)) {
        Write-Host "  $name zaten kurulu (doğrulandı)" -ForegroundColor Green
        continue
    }
    $url = "https://github.com/tesseract-ocr/tessdata_best/raw/$Version/$name"
    Write-Host "  $name indiriliyor…"
    Invoke-WebRequest -Uri $url -OutFile $path -UseBasicParsing
    $actual = (Get-FileHash $path -Algorithm SHA256).Hash.ToLower()
    if ($actual -ne $expected) {
        Remove-Item $path -Force
        Write-Host "  $name doğrulanamadı (SHA-256 farklı). Dosya silindi; tekrar dene." -ForegroundColor Red
        exit 1
    }
    Write-Host "  $name kuruldu (doğrulandı)" -ForegroundColor Green
}

Write-Host ""
Write-Host "OCR hazır: $Target" -ForegroundColor Cyan
if ($Target -ne "C:\AI\tessdata") {
    Write-Host ".env dosyasına şunu ekle: ADA_TESSDATA_DIR=$Target" -ForegroundColor Yellow
}
