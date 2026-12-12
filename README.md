# Akıllı Doküman Analizi

Çukurova Üniversitesi bitirme projesi · Hasan PÖL (2023238064)

Türkçe PDF dokümanlarını yükleyip onlara soru sorabildiğin, tamamen **kendi bilgisayarında** (internetsiz, ücretsiz) çalışan bir soru-cevap uygulaması. Cevaplar dokümandan bulunan parçalara dayanır. Her cevabın altındaki **Kullanılan parçalar** panelinde hangi dosyanın hangi sayfasının kullanıldığı görünür; tek tıkla PDF o sayfada açılır. Model cevabın içine `[1]` gibi numara yazarsa (bugün BİLGE yazıyor) o numara da tıklanabilir olur.

**RAG (Retrieval-Augmented Generation, getirme destekli üretim):** Önce soruya en yakın doküman parçaları bulunur (getirme). Sonra bu parçalar soruyla birlikte dil modeline verilir ve model cevabı bu parçalara bakarak yazar (üretim).

Bu, projenin 2. sürümüdür (v2: FastAPI + React). İlk sürüm (v1, Streamlit) `v1-streamlit` git etiketinde durur. Notları `docs/archive/v1/` klasöründedir.

## Nasıl çalışır

1. **PDF okuma:** PyMuPDF her sayfanın metnini çıkarır. Şifreli, bozuk ya da taranmış (metinsiz) PDF'te Türkçe hata mesajı verilir.
2. **Parçalama:** Metin 500 karakterlik parçalara bölünür (art arda iki parça 50 karakter ortak).
3. **Embedding:** Her parça `embeddinggemma` modeliyle bir sayı dizisine (vektöre) çevrilip Chroma'ya kaydedilir.
4. **Arama:** Soru da vektöre çevrilir, seçili dokümanlarda en yakın 4 parça getirilir. "Peki bunun cezası ne?" gibi devam sorularında arama metni önceki soruyla birleştirilir.
5. **Cevap:** Parçalar, son 3 soru-cevap ve soru seçilen modele gider. Cevap ekrana kelime kelime akar. Bilgi parçalarda yoksa model "Bu bilgi dokümanda yok." der.

Üç model seçilebilir:

| Model | Ne zaman | Nasıl çalışır |
|---|---|---|
| Ministral 3B (varsayılan) | Hızlı cevap, ilk kelime ~0,5 sn | Ollama |
| Ministral 8B | Daha doğru, ilk kelime ~0,9 sn | Ollama |
| BİLGE 9B (deneysel) | Türkçe odaklı Base model, ilk kelime ~2 sn | llama.cpp `llama-server` (isteğe bağlı kurulum) |

Ayrıntılı mimari: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Ölçülen sonuçlar: [docs/RESULTS.md](docs/RESULTS.md).

## Ölçülen sonuçlar (özet)

63 soruluk test seti, iki doküman. Ayrıntı ve yöntem: [docs/RESULTS.md](docs/RESULTS.md).

| Ölçüt | v1 | v2 |
|---|---|---|
| Doğru parça ilk 4 içinde (Recall@4) | 0,95 | 0,95 |
| Doğru parça ilk sırada (Recall@1), aynı Ollama sürümünde | 0,70 | 0,70 |
| Cevap puanı, 3B (114 üzerinden) | 91 | 90 (±2 gürültü içinde) |
| Cevap puanı, 8B | 97 | 98 |
| Gerçekten dokümanda olmayan 6 soruda "yok" (3B / 8B) | 6/6 | 6/6 / 6/6 |
| 112 sayfalık PDF'i işleme | 19,9 sn | 15,4 sn |
| Otomatik test | yok | 249 Python + 25 arayüz testi, çekirdek kapsamı %97 |

## Gereksinimler

| Gereken | Not |
|---|---|
| Windows 10/11 (64 bit) | Betikler PowerShell 5.1 ile çalışır |
| Python 3.13 | python.org; kurulumda "Add python.exe to PATH" işaretli |
| Ollama | ollama.com (0.40 ve üstü). Modelleri yerelde çalıştırır |
| Node.js LTS | nodejs.org. Yalnız arayüzü **derlemek** için. Derlendikten sonra çalışırken gerekmez |
| Bellek ve disk | 16 GB RAM önerilir. NVIDIA ekran kartı (6 GB) hızlandırır, şart değil. Modeller ~10 GB |
| BİLGE 9B (isteğe bağlı) | Model dosyası (GGUF) ve özel derlenmiş `llama-server`. Yoksa diğer iki model çalışır |

## Kurulum (bir kez)

PowerShell'de proje klasöründe (`C:\Bitirmeprojesi`):

```powershell
# 1) Modeller (Ollama kurulu olmalı)
ollama pull ministral-3:3b
ollama pull ministral-3:8b
ollama pull embeddinggemma

# 2) Python ortamı: denenmiş tam sürümler + uygulamanın kendisi
py -3.13 -m venv backend\.venv
backend\.venv\Scripts\pip install -r backend\requirements.lock
backend\.venv\Scripts\pip install -e "backend[dev]" --no-deps

# 3) Arayüz paketleri (Node.js gerekir). Derlemeyi başlatıcı kendisi yapar.
npm --prefix frontend ci

# 4) Makineye özel ayarlar (BİLGE kullanılmayacaksa bu adım atlanabilir)
Copy-Item .env.example .env   # sonra .env içindeki BİLGE yollarını düzenle
```

**Masaüstü kısayolu:** `Baslat.bat`'a sağ tık → Gönder → Masaüstü (kısayol oluştur). Kısayolun Özellikler'inden simgeyi `frontend\public\favicon.ico` yap.

## Çalıştırma

`Baslat.bat`'a (ya da masaüstü kısayoluna) çift tıkla. Başlatıcı ([scripts/start.ps1](scripts/start.ps1)) sırasıyla şunları yapar:

1. Ollama kapalıysa başlatır.
2. Arayüz derlenmemişse ya da kaynaklar değişmişse derler (~2 sn).
3. Uygulamayı `http://127.0.0.1:8000/` adresinde başlatır ve tarayıcıyı açar (ölçülen: ~6 sn).

Kapatmak için açılan siyah pencereyi kapat. BİLGE seçilirse `llama-server` uygulama tarafından açılır. 15 dakika kullanılmazsa ekran kartı belleği boşalsın diye kapatılır.

**Kullanım:** Kenar menüsünden ya da mesaj kutusundaki **+** ile PDF ekle. Kapsam kutucuklarıyla hangi dokümanlarda aranacağını seç ve soru yaz. Doküman seçili değilse model genel sohbet yapar. **Dokümanlar** sayfası PDF önizlemesini, sayfa metnini ve parçaları gösterir. **Laboratuvar** sayfası aramanın iç işleyişini (sıralar, skorlar, modele giden istem) ve deney tablosunu gösterir.

**Verin nerede:** `data\` klasöründe (veritabanı, vektörler, PDF kopyaları, günlükler; git dışı). Yedek almak için önce uygulamayı kapat, sonra şunu çalıştır: `powershell -ExecutionPolicy Bypass -File scripts\backup-data.ps1` (çıktı: `backups\ada-data-<tarih>.zip`).

## Geliştirme

| İş | Komut (proje kökünde) |
|---|---|
| Bütün kontroller (lint, tip, test, derleme) | `powershell -ExecutionPolicy Bypass -File scripts\check.ps1` |
| Backend, otomatik yeniden yükleme (8000) | `scripts\dev-backend.ps1` · API belgesi: http://127.0.0.1:8000/docs |
| Arayüz, anlık yenileme (5173) | `scripts\dev-frontend.ps1` |
| Arama ölçümü | `backend\.venv\Scripts\python -m eval.runners.retrieval --label <ad>` |
| Cevap ölçümü | `backend\.venv\Scripts\python -m eval.runners.generation run --label <ad> --model ministral-3b` |
| Ayar değişince yeniden indeksleme | `backend\.venv\Scripts\python -m app.cli reindex` (`backend` klasöründe) |

Çalışma kuralları (insanlar ve yapay zekâ ajanları için): [AGENTS.md](AGENTS.md). Plan: [docs/PLAN.md](docs/PLAN.md). İlerleme günlüğü: [docs/ILERLEME.md](docs/ILERLEME.md). Kodun faz faz sade anlatımı: [docs/walkthrough/](docs/walkthrough/).

## Klasörler

```
Baslat.bat              masaüstü kısayolunun hedefi → scripts\start.ps1
backend\                FastAPI uygulaması (app\) ve testleri (tests\)
frontend\               React arayüzü (src\); derlenmiş hâli frontend\dist (git dışı)
eval\                   test setleri, ölçüm betikleri, sonuçlar
scripts\                başlatma, yedekleme, kontrol ve geliştirme betikleri
docs\                   plan, ilerleme, mimari, sonuçlar, demo senaryosu, kod anlatımı
data\                   çalışma verisi (git dışı)
```

## Sorun giderme

| Belirti | Neden | Çözüm |
|---|---|---|
| Uygulamada "Ollama kapalı" | Ollama çalışmıyor | Başlat menüsünden Ollama'yı aç; sayfa kendiliğinden düzelir |
| "Model kurulu değil" | Model indirilmemiş | Mesajdaki `ollama pull …` komutunu çalıştır |
| BİLGE "kurulu değil" | `.env`'de yol yok ya da yanlış | `ADA_BILGE_MODEL_PATH` ve `ADA_LLAMA_SERVER_PATH` yollarını düzelt |
| Kenar menüsünde "Güncelleme gerekli" | Parçalama/embedding ayarı değişmiş | `backend` klasöründe `.venv\Scripts\python -m app.cli reindex` |
| Başlatıcı "Port 8000 kullanılıyor" diyor | Başka program aynı portta | Programı kapat ya da `scripts\start.ps1 -Port 8010` |
| Ölçüm sayıları önceki raporla az farklı | Ollama kendini güncellemiş olabilir | Karşılaştırmayı aynı sürümde yap (`ollama --version`), bkz. RESULTS |

## Sınırlılıklar

Taranmış PDF için OCR (görüntüden metin okuma) yok. Test soruları dokümanlar bilinerek ekip tarafından yazıldı. Cevap puanlarını 8B model hakem olarak verdi, elle puanlamayla uyumu ölçüldü (κ 0,73). BİLGE Base modeli olduğu için "yok" sorularından birinde genel bilgiyle cevap verdi (5/6).

## Atıf

BİLGE 9B: "Bilge ile geliştirilmiştir", `bilge-community-1.0` lisansı (ayrıntı: [docs/spikes/bilge.md](docs/spikes/bilge.md)). Cam arayüz bileşenleri: liquid-glass (MIT).
