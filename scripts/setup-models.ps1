# Ministral 8B ve yeniden sıralayıcı modelini kurar (F14, PLAN K-44, K-45).
# Kullanım (proje kökünde):  powershell -ExecutionPolicy Bypass -File scripts\setup-models.ps1
#
# İki GGUF dosyası iner (toplam ~5,3 GB) ve SHA-256 ile doğrulanır:
#   - Ministral-3-8B-Instruct-2512-IQ4_XS  (4,7 GB): 6 GB'lık ekran kartına bütünüyle sığan 8B.
#     Ollama'daki sürüm sığmadığı için modelin yarısı işlemcide, birkaç kat yavaş çalışıyordu.
#   - bge-reranker-v2-m3-Q8_0              (0,6 GB): aramadan gelen 50 parçayı soruya göre
#     yeniden sıralayan küçük model.
# İkisi de .env'deki ADA_LLAMA_SERVER_PATH programıyla çalışır; uygulama kendisi açıp kapatır.
# Dosyalar yoksa uygulama yine çalışır: 8B Ollama'dan, arama yeniden sıralamasız.
# İndirme yarıda kesilirse betiği yeniden çalıştır; kaldığı yerden sürer.

param([string]$Target = "C:\AI\models")

$ErrorActionPreference = "Stop"
$Files = @(
    @{
        Name = "Ministral-3-8B-Instruct-2512-IQ4_XS.gguf"
        Url = "https://huggingface.co/bartowski/mistralai_Ministral-3-8B-Instruct-2512-GGUF/resolve/main/mistralai_Ministral-3-8B-Instruct-2512-IQ4_XS.gguf"
        Hash = "00e484724c9faee95c900515cce71f0747a30a954ff576233c38858771edf458"
        Setting = "ADA_MINISTRAL_8B_MODEL_PATH"
    },
    @{
        Name = "bge-reranker-v2-m3-Q8_0.gguf"
        Url = "https://huggingface.co/gpustack/bge-reranker-v2-m3-GGUF/resolve/main/bge-reranker-v2-m3-Q8_0.gguf"
        Hash = "a43c7c9b11a4c1517e5bf95151960e1621d1b72f7a493364b01e386cf1aaa1d3"
        Setting = "ADA_RERANKER_MODEL_PATH"
    }
)

function Test-Hash([string]$Path, [string]$Expected) {
    return (Get-FileHash $Path -Algorithm SHA256).Hash.ToLower() -eq $Expected
}

New-Item -ItemType Directory -Force $Target | Out-Null
foreach ($file in $Files) {
    $path = Join-Path $Target $file.Name
    if (Test-Path $path) {
        Write-Host "  $($file.Name) denetleniyor…"
        if (Test-Hash $path $file.Hash) {
            Write-Host "  $($file.Name) zaten kurulu (doğrulandı)" -ForegroundColor Green
            continue
        }
        Write-Host "  Var olan dosya beklenenden farklı: $path" -ForegroundColor Red
        Write-Host "  Üzerine yazılmadı. Taşı ya da sil, sonra yeniden çalıştır." -ForegroundColor Red
        exit 1
    }
    # Yarım dosya ayrı adla durur; asıl ad yalnız doğrulanmış dosyaya verilir.
    $part = "$path.part"
    Write-Host "  $($file.Name) indiriliyor…"
    & curl.exe --location --fail --retry 3 --continue-at - --output $part $file.Url
    if ($LASTEXITCODE -ne 0) {
        Write-Host "  İndirme tamamlanmadı. Betiği yeniden çalıştır; kaldığı yerden sürer." -ForegroundColor Red
        exit 1
    }
    if (-not (Test-Hash $part $file.Hash)) {
        Remove-Item $part -Force
        Write-Host "  $($file.Name) doğrulanamadı (SHA-256 farklı). Dosya silindi; tekrar dene." -ForegroundColor Red
        exit 1
    }
    Move-Item $part $path
    Write-Host "  $($file.Name) kuruldu (doğrulandı)" -ForegroundColor Green
}

Write-Host ""
Write-Host ".env dosyasında şu satırlar olmalı:" -ForegroundColor Cyan
foreach ($file in $Files) { Write-Host "  $($file.Setting)=$(Join-Path $Target $file.Name)" }
