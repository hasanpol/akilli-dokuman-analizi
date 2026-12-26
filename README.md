# Akıllı Doküman Analizi

Çukurova Üniversitesi bitirme projesi · Hasan PÖL (2023238064)

Türkçe dokümanları (PDF, taranmış PDF, Word, PowerPoint, Excel, CSV, metin, HTML, görüntü) yükleyip onlara soru sorabildiğin, dokümanın tamamını analiz ettirebildiğin, tamamen **kendi bilgisayarında** (internetsiz, ücretsiz) çalışan bir soru-cevap uygulaması. Cevaplar dokümandan bulunan parçalara dayanır. Cevabın içindeki `[1]` gibi numaralar hangi dosyanın hangi sayfasının kullanıldığını gösterir; tıklayınca alıntı ve o sayfa sağdaki panelde açılır.

**RAG (Retrieval-Augmented Generation, getirme destekli üretim):** Önce soruya en yakın doküman parçaları bulunur (getirme). Sonra bu parçalar soruyla birlikte dil modeline verilir ve model cevabı bu parçalara bakarak yazar (üretim).

Arka uç FastAPI (Python), arayüz React ile yazıldı.

## Nasıl çalışır

1. **Okuma (her biçim):** Her dosya önce sayfalara bölünmüş metne ve bir **önizleme PDF'ine** çevrilir; atıflardaki sayfa numarası bu önizlemeye göredir (sunumda 1 slayt = 1 sayfa). PDF'i PyMuPDF okur. Metni olmayan ya da bozuk görünen sayfalar **OCR** ile (Tesseract, Türkçe + İngilizce, yan ya da ters taranmış sayfa kendiliğinden döndürülür) okunur. Word'de başlıklar, listeler, tablolar ve metin kutuları; PowerPoint'te slayt metni, tablolar, grafik verileri ve konuşmacı notları; Excel/CSV'de her satır sütun adlarıyla ("Ay: Ocak · Tutar: 1000") okunur. Belgelerin ve sunumların içindeki resimlerdeki yazı da OCR ile okunur. Eski biçimler (.doc, .ppt, .xls, .odt…) LibreOffice kuruluysa çevrilir; değilse hangi biçimle kaydedileceği söylenir. Şifreli, bozuk ya da okunamayan dosyada Türkçe hata mesajı verilir.
   - **Uzun Excel/CSV tabloları** (sayfa başına 50.000 satıra kadar) ayrıca SQLite'a yazılır. "Kaç tane", "ortalama kaç", "en çok hangisi" gibi soruları bütün satırlar üzerinden veritabanı hesaplar; model yalnız hangi işlemin ve koşulun gerektiğini seçer. Cevabın altında kullanılan koşul yazar.
2. **Parçalama:** Metin madde ve başlık sınırlarından, en çok 1200 karakterlik parçalara bölünür.
3. **Embedding:** Her parça `embeddinggemma` modeliyle bir sayı dizisine (vektöre) çevrilip Chroma'ya kaydedilir.
4. **Arama:** Soru hem anlamıyla (vektör) hem kelimeleriyle (BM25) aranır; gelen 50 parçayı küçük bir model soruya göre yeniden sıralar. Sohbette önceki sözlerin de aramaya katılır.
5. **Cevap:** En iyi parçalar ve soru modele gider. Model önce dayandığı hükmü, sonra değerlendirmesini, en son cevabı yazar; ekrana yalnız cevap akar, gerisi cevabın altındaki **Değerlendirme** kapsülünde açılır. Bilgi parçalarda yoksa model "Bu bilgi dokümanda yok." der. Cevabın altında kaynak sayısı, dosya adı ve sayfa tek satırda durur; **kaynak** kapsülü alıntı kartlarını, skorları ve modele giden öbür parçaları açar. Bir kaynağa ya da `[n]` atfına tıklayınca sağdaki **kaynak panelinde** alıntı ve PDF'in o sayfası açılır. Yeni sohbet bütün dokümanlarla açılır; kapsam yazı kutusunun üstündeki çiplerle daraltılır; `Ctrl+K` komut paletiyle sohbet ve dokümanlara atlanır.
6. **Yorumlu mod:** Yazı kutusundaki **Kaynağa sadık / Yorumlu** düğmesiyle seçilir. Yorumlu modda cevap yine `[n]` atıflıdır; altına ayrıca modelin **Değerlendirme**'si (ne anlama geldiği, nelere dikkat edilmeli) eklenir. En güvenilir sonucu 8B verir.
7. **Doküman analizi:** Dokümanın tamamı bölüm bölüm okunur, notlar birleştirilir ve **Özet / Ana konular / Önemli bilgiler / Değerlendirme** raporu `(s. N)` sayfa atıflarıyla yazılır. Doküman sayfasındaki **Analiz** sekmesinden ya da sohbette "Bu dokümanı özetle" diyerek açılır. Rapor saklanır; ikinci açılış anında gelir (112 sayfa ilk seferde ~2 dk, 3B). 30 sayfaya kadar olan dokümanların analizi yüklemeden sonra arka planda kendiliğinden hazırlanır; bu sırada sorulan soru beklemez.

Üç model seçilebilir:

| Model | Ne zaman | Nasıl çalışır |
|---|---|---|
| Ministral 8B (varsayılan) | En doğru cevap, uzun mevzuat sorusunda ~13 sn | llama.cpp `llama-server`; dosyası yoksa Ollama |
| Ministral 3B | Daha hızlı, daha az doğru | Ollama |
| BİLGE 9B (deneysel) | Türkçe odaklı Base model, ilk kelime ~2 sn | llama.cpp `llama-server` (isteğe bağlı kurulum) |

Ayrıntılı mimari: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Bütün ölçümlerin geçmişi: [docs/RESULTS.md](docs/RESULTS.md).

## Ölçülen sonuçlar (özet)

**Temel yapılandırma:** 500 karakterlik parçalar, yalnız anlamsal arama, modele giden 4 parça ve kısa istem. **Son hâl:** uygulamanın bugünkü varsayılanları.

| Ölçüt | Temel yapılandırma | Son hâl |
|---|---|---|
| Çukurova Üniversitesi mevzuatı, 115 soru, 8B (100 üzerinden) | 36,4 (ön puan) | **71,1** (yazarın puanı; [ayrıntı](eval/results/F18_sonuc.md)) |
| Aynı testte bir cevabın tamamı, ortanca | 6,4 sn (128 cevabın 54'ü yalnız "yok") | 12,6 sn |
| Doğru parça ilk sırada (Recall@1), 63 soruluk set | 0,70 | **0,95** |
| Doğru parça ilk 4 içinde (Recall@4) | 0,95 | **0,98** |
| Cevap puanı, 8B (114 üzerinden) | 98 | **111** |
| Cevap puanı, 3B | 90 | **101** |
| Belgede olmayan 6 soruda "yok" deme (8B / 3B) | 6/6 / 6/6 | 6/6 / 6/6 |
| Word, PowerPoint, Excel ve taranmış PDF seti, 8B / 3B (62 üzerinden) | 62 / 59 | 59 / 56 (geriledi) |

Hız (RTX 4050 Laptop, 6 GB): 112 sayfalık test PDF'i 8B yüklüyken 6–10 sn'de, 53 mevzuat belgesi 42 sn'de hazır. 112 sayfanın doküman analizi 3B ile 122 sn.

Otomatik test: 525 backend (9'u açık Ollama ya da BİLGE ister) ve 75 arayüz testi; `app/rag` ile `app/services` kapsamı %94.

## Gereksinimler

| Gereken | Not |
|---|---|
| Windows 10/11 (64 bit) | Betikler PowerShell 5.1 ile çalışır |
| Python 3.13 | python.org; kurulumda "Add python.exe to PATH" işaretli |
| Ollama | ollama.com (0.40 ve üstü). Modelleri yerelde çalıştırır |
| Node.js LTS | nodejs.org. Yalnız arayüzü **derlemek** için. Derlendikten sonra çalışırken gerekmez |
| Bellek ve disk | 16 GB RAM önerilir. NVIDIA ekran kartı (6 GB) hızlandırır, şart değil. Modeller ~15 GB |
| BİLGE 9B (isteğe bağlı) | Model dosyası (GGUF) ve özel derlenmiş `llama-server`. Yoksa diğer iki model çalışır |

## Kurulum (bir kez)

PowerShell'de proje klasöründe (`C:\Bitirmeprojesi`):

```powershell
# 1) Modeller (Ollama kurulu olmalı)
ollama pull ministral-3:3b
ollama pull ministral-3:8b
ollama pull embeddinggemma

# 8B'nin ekran kartına sığan sürümü ve yeniden sıralayıcı (~5,3 GB; llama-server gerekir)
powershell -ExecutionPolicy Bypass -File scripts\setup-models.ps1

# 2) Python ortamı: denenmiş tam sürümler + uygulamanın kendisi
py -3.13 -m venv backend\.venv
backend\.venv\Scripts\pip install -r backend\requirements.lock
backend\.venv\Scripts\pip install -e "backend[dev]" --no-deps

# 3) Arayüz paketleri (Node.js gerekir). Derlemeyi başlatıcı kendisi yapar.
npm --prefix frontend ci

# 4) Makineye özel ayarlar: model dosyalarının ve llama-server'ın yolları
Copy-Item .env.example .env   # sonra .env içindeki yolları düzenle
```

**Masaüstü kısayolu:** `Baslat.bat`'a sağ tık → Gönder → Masaüstü (kısayol oluştur). Kısayolun Özellikler'inden simgeyi `frontend\public\pol-baslat.ico` yap.

## Çalıştırma

`Baslat.bat`'a (ya da masaüstü kısayoluna) çift tıkla. Başlatıcı ([scripts/start.ps1](scripts/start.ps1)) sırasıyla şunları yapar:

1. Ollama kapalıysa başlatır.
2. Arayüz derlenmemişse ya da kaynaklar değişmişse derler (~2 sn).
3. Uygulamayı `http://127.0.0.1:8000/` adresinde başlatır ve tarayıcıyı açar (ölçülen: ~6 sn).

Kapatmak için açılan siyah pencereyi kapat. Model sunucularını uygulama kendisi açar; uzun süre kullanılmazsa ekran kartı belleği boşalsın diye kapatır.

**Kullanım:** Kenar menüsündeki **Yükle** dosyayı Kütüphane'ye ekler; mesaj kutusundaki **Sohbete yükle** ayrıca o sohbete de ekler. **Kütüphaneden seç** ile hangi dokümanlarda aranacağını seç ve soru yaz. Doküman seçili değilse model genel sohbet yapar. **Dokümanlar** sayfası önizlemeyi, analiz raporunu, sayfa metnini ve parçaları gösterir; PDF dışı dosyanın orijinali de indirilebilir. **Laboratuvar** sayfası aramanın iç işleyişini (sıralar, skorlar, modele giden istem) ve deney tablosunu gösterir.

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
| Taranmış PDF ya da görüntü okunmuyor, Dokümanlar sayfasında "OCR kurulu değil" | Türkçe OCR verisi yok | `powershell -ExecutionPolicy Bypass -File scripts\setup-ocr.ps1` (verisi `C:\AI\tessdata`, yol `.env`'de `ADA_TESSDATA_DIR`) |
| .doc / .ppt / .xls yüklenmiyor | LibreOffice kurulu değil | Dosyayı Word/PowerPoint/Excel'de .docx/.pptx/.xlsx olarak kaydet ya da LibreOffice kur (`ADA_LIBREOFFICE_PATH`) |
| Ölçüm sayıları önceki raporla az farklı | Ollama kendini güncellemiş olabilir | Karşılaştırmayı aynı sürümde yap (`ollama --version`), bkz. RESULTS |

## Sınırlılıklar

OCR'ın doğruluğu taramanın kalitesine bağlıdır; el yazısı okunmaz. Analiz raporu ve Değerlendirme modelin yorumudur, karar vermeden önce atıf verilen sayfalar kontrol edilmelidir. Yorumlu modda 3B, dokümanda olmayan bir ayrıntıyı bir kez genel bilgiyle tamamladı ("yok" 5/6; 8B 6/6). Mevzuat testinde yaklaşık beş cevaptan biri yanlış bilgi içeriyor; önemli cevaplarda alıntı okunmalıdır. 63 soruluk set, dokümanlar bilinerek hazırlandı ve puanlarını 8B modeli hakem olarak verdi. Mevzuat puanlarının 24 soruluk rastgele örneğini proje sahibi ayrıca puanladı (korelasyon 0,94); proje dışından bir değerlendirici yok. BİLGE Base modeli olduğu için "yok" sorularından birinde genel bilgiyle cevap verdi (5/6).

## Atıf

BİLGE 9B: "Bilge ile geliştirilmiştir", `bilge-community-1.0` lisansı (ayrıntı: [docs/spikes/bilge.md](docs/spikes/bilge.md)). Cam arayüz bileşenleri: liquid-glass (MIT).
