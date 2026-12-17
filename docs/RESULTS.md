# v1 → v2 kalite ölçümleri

12 Aralık 2026, Faz 8. Üç modelin regresyon ölçümü tamamlandı. Kalite kapıları PLAN K-24/K-25/K-26 kararlarıyla geçti; elle arayüz turu F9.5 demo provasına devredildi.

## Yöntem

Arama: 63 soruluk setin cevaplanabilir 57 sorusu, 186 parça, dense, k=4, v1 devam kuralı. Üretim: aynı set, `rag_chat@v1` / `rag_base@v1`, sıcaklık 0 ve seed 42. Gerçek uygulama servisleri ve geçici `ADA_DATA_DIR` kullanılır. Gerçek kullanıcı verisine yazılmaz. Üç model aynı arama altyapısını kullanır; üretim koşuları ayrı yürütülür.

| Ölçüt | v1 | Faz 8 v2 | Durum |
|---|---|---|---|
| Q1 Recall@4 | 0,95 | 54/57 ≈ 0,95 | Önceki düzey korundu |
| Q2 Recall@1 | 0,72 (Ollama 0.40.21); aynı ortamda yeniden ölçülen v1 **0,70** | 40/57 ≈ 0,70 | Geçti: aynı ortamda v1 ile 57/57 aynı sıra (K-24); hedef 0,80 tutmadı |
| Recall@2 | 0,91; aynı ortamda v1 0,89 | 51/57 ≈ 0,89 | v1 ile eşit |
| MRR | — | 0,818 | Ölçüldü |
| Q3 3B üretim | 91/114 | 90/114 | §5.4 ±2 toleransı içinde |
| Q4 8B üretim | 97/114 | 98/114 | Geçti |
| Q5 3B yanlış yok | 4–5 | 4/57 | ≤5 geçti |
| Q6 gerçek yok | 6/6 | 3B ve 8B 6/6; BİLGE 5/6 | Geçti (Q6 sohbet modelleri içindir, K-25). BİLGE soru 39'u F3'te de kaçırdı; sınırlılık |
| Q7 devam soruları | 8/10 | Arama 9/10, kontrol ihlali 0/2 | Arama düzeyi geçti; ayrı üretim puanı değildir |
| Q8 sıcak 3B ilk token (medyan) | — | 499 ms | ≤ 1 sn geçti |
| Q9 112 sayfa işleme | 19,9 sn | 15,4 sn, 672 parça | ≤25 sn geçti |
| Q10 BİLGE | — | 63/63 cevap durdu; TTFT 2052 ms | Durma kontrolü geçti |
| Q11 çekirdek kapsamı | Yok | %97, her modül ≥ %93 | Geçti |
| Q12 arayüz kabulü | — | Otomatik kontroller geçti | Elle tur F9.5 demo provasında (K-26) |

## Arama farkı

**Kök neden (F8.5):** Ollama 12 Aralık 07:18'de kendiliğinden 0.40.21 → 0.40.22 güncellendi. F2 ölçümü güncellemeden önce, F8 ölçümü sonra yapıldı. v1'in kendi `Kod/olcum.py` fonksiyonları bugünkü ortamda, bellekteki Chroma ile çalıştırıldı: R@1/2/4/6/8 = 0,70 / 0,89 / 0,95 / 0,96 / 0,98 ve 57 sorunun 57'sinde kanıt sırası `f8_dense` ile aynı. Yani v2 v1'in gerisinde değil; sayılar ortamla birlikte oynuyor. Ayrıntı ve betik: `eval/results/f8_v1_ayni_ortam.md`; deney satırı `f8_v1_kod_ayni_ortam`. Karar: PLAN K-24. Önlem: demo öncesi Ollama otomatik güncellemesi kapatılır (R14).

İlk inceleme: `eval/results/runs/f8_dense.csv` ile F2 eşdeğerlik koşusu karşılaştırıldı: soru 1'de kanıt sırası 1→2, soru 9'da 2→3. Diğer kanıt sıraları aynı. Soru 1'de sayfa 1 ve 27'nin yakın skorları yer değiştirdi. Bunun nedeni henüz kanıtlanmadı; modele, arama ayarına ya da eşiklere bu sonucu gizlemek için müdahale edilmedi. @4'te bulunamayan sorular yine 2, 43, 57.

Komut: `backend/.venv/Scripts/python.exe -m eval.runners.retrieval --label f8_dense --retriever dense`. Koşu 59,3 sn; aynı ayarlı `f8_dense_repeat` 8,3 sn ve aynı sonuçlar. Fark yeniden üretildi; ayrıntılar `experiments.csv` içinde.

Teşhis koşusu `f8_dense_cpu`: yalnız süreç ortamında `ADA_EMBED_NUM_GPU=0`, 30,8 sn; R@1/2/4/6/8 = 0,72 / 0,89 / 0,95 / 0,96 / 0,98, MRR 0,827. CPU/GPU yürütmesi sıralamayı etkiliyor; tam kök nedenin Ollama çekirdeği, sayısal hassasiyet ya da başka bir alt katman olduğu henüz ayrıştırılmadı. Bu deney varsayılan yapılmadı: CPU ayarında üretim puanları ve Q9 yeniden sınanmadı. `.env` değiştirilmedi.

Devam seti: `python -m eval.runners.followup --label f8_followup_dense --retriever dense`, 9,6 sn, 9/10 ve kontrol ihlali 0/2. PDF: `backend` içinde `.venv/Scripts/python.exe -m pytest tests/integration/test_edge_cases.py::test_112_sayfa_25_saniyede -s -q`, 1 passed; 112 sayfa/672 parça/15,4 sn.

## Arayüz ve hata dayanıklılığı

Hakem `h2` ile tamamlanmış üretim puanları: **3B 90/114, 8B 98/114, BİLGE 65/114**, puansız soru 0. BİLGE'nin önceki hibrit koşusu 70/114 idi; bu koşu dense kullandığından fark yalnız sürüm gerilemesi olarak yorumlanamaz. Hiçbir modelde token sınırına takılarak biten cevap yok. Ayrı özet: `eval/results/f8_generation_summary.csv`.

3B `f8_gen_3b.csv`: 63 cevap kaydedildi; gerçek yok soruları 6/6, yanlış yok 4/57 (2, 11, 43, 46). İlk komut CSV'yi yazdıktan sonra konsoldaki `→` karakterinde cp1254 kodlama hatasıyla çıktı; veri dosyası 63 satırla doğrulandı. Sonraki koşular `PYTHONIOENCODING=utf-8` ile çalıştırılır.

8B `f8_gen_8b.csv`: 63 cevap, 5,2 dakika; gerçek yok 6/6, yanlış yok 5/57, ilk token medyan 924 ms. BİLGE `f8_gen_bilge.csv`: 63 cevap, 3,2 dakika; gerçek yok 5/6, yanlış yok 10/57, geçerli atıflı cevap 27/47, durmayan cevap 0. Bu koşuların tamamı varsayılan dense aramayı kullanır; F3'teki 8B/BİLGE hibrit sonuçlarıyla birebir aynı yapılandırma değildir. Ollama sürümü 0.40.22.

238 Python ve 25 frontend testi; `scripts/check.ps1` sekiz kontrolü geçti. Kontrollü sağlayıcı hatasıyla model yok, Ollama yok ve token sonrası çökme durumlarında soru/yarım cevap kalıcılığı sınandı. Backend'e erişilemiyorsa yazılan soru korunur.

Rota bölme sonrası başlangıç JS yaklaşık 267 kB gzip, bütün JS yaklaşık 347 kB gzip; en büyük WebP 219.966 bayt. Build bütçeleri 300.000 / 400.000 / 250.000 bayt. Deney CSV'sinin eklenmesiyle toplam birkaç yüz bayt değişir; bütçe build sırasında yeniden ölçülür. WebGL kapalı Chrome turunda üç rota açıldı, dış kaynak 0. Ayrıntılar `accessibility-faz8.md` içindedir.

## Faz 10 (v2.1): çok biçimli okuma ve analiz

13 Aralık 2026. Ayrıntı: `eval/results/F10_kapi.md`.

| Ölçüt | Sonuç |
|---|---|
| Çok biçimli okumadan sonra arama (Q1, Q2) | R@1/R@4 0,70/0,95, MRR 0,818; **57/57 sorunun kanıt sırası F8 ile aynı**, `index_version` aynı |
| 112 sayfa işleme (Q9) | 13,5 sn (okuma + "taranmış mı" denetimi 0,16 sn) |
| OCR (4 sayfalık gerçek tarama) | `tessdata_fast` 3,4 sn, 944 kelime (`best`: 11,0 sn, 946) |
| Yorumlu mod `rag_analysis@v4` | 8B: "yok" **6/6**, atıflı cevap 54/54, atıf geçerliliği %100 · 3B: "yok" 5/6, 54/54, %98,8 (K-34) |
| Doküman analizi, 112 sayfa, 3B | 40 bölüm, 291 sn; ikinci açılış önbellekten 4 ms |
| Varsayılan cevap modu | Değişmedi (`rag_chat@v1`); yorumlu mod isteğe bağlı |

## Faz 11 (v2.2): hız ve doğruluk

14 Aralık 2026. Ayrıntı: `eval/results/F11_hiz.md` ve `eval/results/F11_dogruluk.md`.

| Ölçüt | Önce | Faz 11 |
|---|---|---|
| Açılıştan 20 sn sonra ilk soru, ilk token (H6) | 9,1 sn | **0,69 sn** (açılışta ısınma) |
| Boşta kaldıktan sonra ilk token (H8) | 1,94 sn | 1,02 sn (embedding modeli 30 dk bellekte) |
| 112 sayfa işleme (H1) | 16,2 sn | **3,9 sn** (tekrar eden parça bir kez gömülür; dosya İSG × 4, tekrarsız 112 sayfa ~14 sn) |
| Word → arayüzde "Hazır" (H2) | 1–3 sn yoklama | **2,31 sn** |
| 4 sayfa tarama, OCR (H3) | 4,2 sn | **1,86 sn** (paralel OCR) |
| 112 sayfa analiz, 3B (H4) | 298 sn | **122 sn** (bağlam 8192, kısa notlar; atıfların %100'ü geçerli) |
| ≤ 30 sayfalık doküman analizi (H5) | elle | **yüklemeden ~1 dk sonra kendiliğinden hazır**; arada sorulan sorunun ilk token'ı 0,70 sn |
| Bağlam 8192 ile sohbet | 3B 90/114, 8B 98/114 | aynı; 3B'nin 63 cevabı birebir aynı, "yok" 6/6 |
| Çok biçimli set (Word, PowerPoint, Excel, tarama; 35 soru) | – | 3B **59/62**, 8B **62/62**; arama R@4 1,00 |
| Doğruluk deneyleri (komşu parça, yapı 700/70, `bge-m3`, `qwen3-embedding`) | – | hiçbiri kapıyı geçmedi, varsayılanlar değişmedi (K-40) |

## Faz 13–14: üniversite mevzuatı ve yeni hat

17 Aralık 2026. Ayrıntı ve dikkat edilecekler: `eval/results/F14_sonuc.md`. Yukarıdaki Faz 8 ve 11 sayıları o günkü hattın ölçümüdür.

| Ölçüt | Önce | Faz 14 |
|---|---|---|
| ÇÜ mevzuat testi, saklı 33 soru (8B, 0–100) | 34,8 | **69,1** |
| ÇÜ mevzuat testi, geliştirme 82 soru | 37,0 | **71,2** |
| Mevzuat cevabının tamamı, ortanca | 27,7 sn (F13.6) | **12,9 sn** |
| Q1 / Q2 Recall@4 / Recall@1 | 0,95 / 0,70 | **0,98 / 0,95** |
| Q3 3B üretim | 90/114 | **101/114**, "yok" 6/6 |
| Q4 8B üretim | 98/114 | **111/114**, "yok" 6/6 |
| Çok biçimli set, 3B / 8B | 59 / 62 (62 üzerinden) | 56 / 59 (geriledi) |
| Sıcak ilk kelime, 3B | 0,46 sn | 1,1 sn (geriledi) |

Mevzuat puanını, sistemi geliştiren yapay zekâ ajanı verdi; insan puanı değildir. Yaklaşık beş cevaptan biri hâlâ yanlış bilgi içeriyor.

## Sınırlılıklar

Test soruları dokümanlar bilinerek ekip tarafından hazırlanmıştır. Hakem puanı insan puanı değildir; önceki kalibrasyonu `eval/results/F3_uretim.md` açıklar. Ekran okuyucu, bütün cam durumlarında kontrast, tam klavye turu ve gerçek cihazdaki akıcılık kullanıcı elle doğrulamalı; bu tur F9.5 demo provasında yapılır (K-26). Mutlak arama sayıları Ollama sürümüne ve CPU/GPU yürütmesine duyarlıdır (R14); karşılaştırmalar aynı ortamda yapılmalıdır. BİLGE Base modeli bir "yok" sorusunda (kıdem tazminatı) genel bilgiyle cevap veriyor. Yorumlu modda 3B, kaynakta anılan ama dili yazılmayan Chroma için "Python" diye tamamladı (8B doğru). OCR doğruluğu tarama kalitesine bağlıdır; el yazısı okunmaz. Analiz raporu modelin özetidir; birimi yazmayan tablolarda yorum yapabilir, atıflı sayfalar kontrol edilmelidir. Faz 11'in 112 sayfalık hız dosyası aynı kanunun dört kopyasıdır; tekrar eden parça kazancı gerçek dokümanlarda daha küçüktür. Çok biçimli set kurgusal ve kısa dokümanlardan oluşur; 63'lük setten kolaydır. 8B, kapsamda birden çok doküman varken bir "yok" sorusunu başka dokümandaki bilgiyle cevapladı.

## Rapor için: v1 → v2 yapısal karşılaştırma

| Konu | v1 (Streamlit) | v2 |
|---|---|---|
| Arayüz | Streamlit; her etkileşimde betik baştan çalışır | React 19 + TypeScript, cam bileşenler; sayfalar ayrı paketler |
| Sunucu | Streamlit süreci | FastAPI; REST + SSE; tek port, derlenmiş arayüzü de sunar |
| Cevap | Akar (Streamlit `write_stream`) | Akar (SSE); Durdur; Yeniden üret; bağlantı koparsa soru ve yarım cevap saklanır |
| Modeller | 3B / 8B (Ollama) | 3B / 8B + BİLGE 9B (llama.cpp); VRAM politikası |
| Kaynak gösterme | Cevap altında sayfa listesi | Kullanılan parçalar paneli (dosya, sayfa, skor, alıntı) ve "Kaynak sayfayı aç"; model `[1]` yazarsa tıklanabilir atıf. 3B/8B varsayılan istemde atıf yazmıyor (F8: 0/63), BİLGE 29/63. Atıf isteyen istemler "yok" kapısını geçemedi (K-20) |
| Veri | JSON (sohbetler), CSV (kayıt), göreli yollar | SQLite (şemalı), mutlak yollar, `index_version`, yeniden indeksleme komutu |
| Doküman ekleme | İlerleme çubuğu; işlem bitene kadar sayfa bekler | Arka plan kuyruğu, dosya başına ilerleme, başarısız dosyayı tekrar deneme |
| Ölçüm | Ayrı betik, uygulama kodunun kopyası | `eval/runners` uygulamanın kendi kodunu kullanır; 30+ deney kaydı; 8B hakem (κ 0,73) |
| Test | Yok | 335 Python + 36 arayüz testi (v2.1); tek komutla 8 kontrol |
| Biçimler | Yalnız metinli PDF | PDF (taranmış dahil, OCR), Word, PowerPoint, Excel, CSV, metin, Markdown, HTML, görüntü; eski Office LibreOffice ile |
| Analiz | Yok | Yorumlu cevap modu ve sayfa atıflı doküman analizi raporu |
| Başlatma | `Baslat.bat` → Streamlit | `Baslat.bat` → Ollama kontrolü, derleme, sunucu, tarayıcı (~6 sn) |
