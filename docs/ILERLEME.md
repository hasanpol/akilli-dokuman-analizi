# İLERLEME: Akıllı Doküman Analizi v2

> Bu dosya projenin hafızasıdır. **Her adımdan sonra** güncellenir (kurallar: [`AGENTS.md`](../AGENTS.md)). Ne yapılacağı: [`docs/PLAN.md`](PLAN.md).
> Durum işaretleri: ⬜ bekliyor · 🔄 sürüyor · ✅ bitti · ⛔ engelli · ⏭ atlandı

## ŞU AN

| | |
|---|---|
| Aktif faz | Faz 19: tez hazırlığı. Faz 18 bitti; teslim tarihi belli değil |
| Sürmekte olan adım | – |
| Sıradaki adım | F19.2 (tezin yazılması) Hasan'ın komutunu bekliyor; **yeni oturumda** başlar ve önce `docs/tez/SKILL_KURULUMU.md` okunur. Hasan kılavuzu verdi (2022); danışmana sorulacaklar aynı dosyanın §6'sında. Teslim tablosu hazır: `eval/results/mevzuat/mevzuat_f18.xlsx` (git dışı). Ayrıca Hasan: demo senaryosunu ve güneş paneli dosyasını uygulamada dene |
| Son commit | `F19.1: tez başlığı seçildi` |
| Engeller | – |
| Son güncelleme | 2026-12-27 |

## FAZ ÖZETİ

| Faz | Ad | Durum | Başladı | Bitti | Etiket |
|---|---|---|---|---|---|
| 0 | Zemin, araçlar, teknik keşif | ✅ | 2026-12-12 | 2026-12-12 | `v2-faz0` |
| 1 | Backend çekirdeği ve doküman işleme | ✅ | 2026-12-12 | 2026-12-12 | `v2-faz1` |
| 2 | Arama ve değerlendirme altyapısı | ✅ | 2026-12-12 | 2026-12-12 | `v2-faz2` |
| 3 | LLM katmanı, 3 model, istem sistemi | ✅ | 2026-12-12 | 2026-12-12 | `v2-faz3` |
| 4 | API katmanı | ✅ | 2026-12-12 | 2026-12-12 | `v2-faz4` |
| 5 | Frontend temeli, tasarım sistemi, kabuk | ✅ | 2026-12-12 | 2026-12-12 | `v2-faz5` |
| 6 | Sohbet deneyimi | ✅ | 2026-12-12 | 2026-12-12 | `v2-faz6` |
| 7 | Dokümanlar ve Laboratuvar | ✅ | 2026-12-12 | 2026-12-12 | `v2-faz7` |
| 8 | Kalite, performans, erişilebilirlik | ✅ | 2026-12-12 | 2026-12-12 | `v2-faz8` |
| 9 | Geçiş, temizlik, teslim | ✅ | 2026-12-12 | 2026-12-12 | `v2-faz9`, `v2.0.0` |
| 10 | Çok biçimli doküman ve analiz | ✅ | 2026-12-13 | 2026-12-13 | `v2-faz10`, `v2.1.0` |
| 11 | Hız ve doğruluk | ✅ | 2026-12-14 | 2026-12-14 | `v2-faz11`, `v2.2.0` |
| 12 | Arayüz ve jüri vitrini | ✅ | 2026-12-14 | 2026-12-14 | `v2-faz12`, `v2.3.0` |
| 13 | ÇÜ mevzuat testi (116 senaryo, 8B) | ✅ | 2026-12-16 | 2026-12-17 | `v2-faz13` |
| 14 | 8B'nin potansiyeli: hız, arama, cevap düzeni | ✅ | 2026-12-17 | 2026-12-17 | `v2-faz14` |
| 15 | Sohbet arayüzünün son hâli | ✅ | 2026-12-21 | 2026-12-21 | `v2-faz15` |
| 16 | Büyük tablolar (Excel ve CSV) | ✅ | 2026-12-24 | 2026-12-24 | `v2-faz16` |
| 17 | Karadelik teması | ✅ | 2026-12-24 | 2026-12-24 | `v2-faz17` |
| 18 | Senaryo testinin son koşusu ve teslim | ✅ | 2026-12-25 | 2026-12-25 | `v2-faz18` |
| 19 | Tez hazırlığı | 🔄 | 2026-12-25 | | |

## ADIMLAR

Ayrıntı ve kabul ölçütleri PLAN §8'de. Burada yalnızca takip edilir.

### Faz 0: Zemin, araçlar ve teknik keşif
- [x] F0.1 v1'i dondur (commit, `v1-streamlit` etiketi, kopya dosyaları ve `Veri/yedek_faz6` temizliği; silme 12 Aralık'ta kullanıcı onayıyla yapıldı)
- [x] F0.2 Repo hijyeni (`.gitattributes`, `.editorconfig`, `.gitignore`, renormalize)
- [x] F0.3 Node.js LTS kurulumu
- [x] F0.4 Hedef klasör iskeleti + klasör README'leri
- [x] F0.5 Python v2 ortamı (`pyproject.toml`, `backend\.venv`, `scripts/check.ps1`)
- [x] F0.6 Spike: BİLGE (VRAM, hız, bayraklar, embedding birlikte çalışıyor mu, stop) → `docs/spikes/bilge.md`
- [x] F0.7 Spike: liquid-glass (bileşen prop'ları, WebGL maliyeti, sürümler) → `docs/spikes/liquid-glass.md`
- [x] F0.8 Kapanış (`check.ps1` yeşil, legacy açılıyor, `v2-faz0`)

### Faz 1: Backend çekirdeği ve doküman işleme
- [x] F1.1 `core/config.py` + `.env.example` (mutlak yollar, `ADA_DATA_DIR`)
- [x] F1.2 `core/errors.py` + `core/logging.py`
- [x] F1.3 `rag/ingestion` (loader, cleaner, chunker v1, fingerprint)
- [x] F1.4 `storage` (SQLite şeması, dosya deposu, Chroma adaptörü, telemetri kapalı)
- [x] F1.5 `rag/embedding`
- [x] F1.6 `services/ingestion.py` (tekilleştirme, ilerleme, geri alma, index_version)
- [x] F1.7 Uç durum testleri (bozuk, şifreli, taranmış, 112 sayfa)
- [x] F1.8 Walkthrough + `v2-faz1`

### Faz 2: Arama ve değerlendirme altyapısı
- [x] F2.1 Veri setlerini ve v1 sonuçlarını `eval/`'e kopyala
- [x] F2.2 `rag/retrieval` (dense + filtre)
- [x] F2.3 `eval/runners/retrieval.py` (Recall@k, MRR)
- [x] F2.4 v1 eşdeğerliği kapısı (Recall@4 = 0,95 ± 0,02)
- [x] F2.5 Deneyler: önekler, parçalama, BM25+RRF, MMR, k/eşik, (pymupdf4llm)
- [x] F2.6 v2 arama yapılandırması + `index_version` + `reindex`
- [x] F2.7 `rag/query/followup.py` + devam seti ölçümü
- [x] F2.8 Testler, walkthrough, `v2-faz2`

### Faz 3: LLM katmanı, 3 model ve istem sistemi
- [x] F3.1 `llm/base.py` + `OllamaProvider`
- [x] F3.2 `LlamaCppProvider` + `llm/process.py` (llama-server yaşam döngüsü)
- [x] F3.3 `llm/manager.py` (kayıt defteri, VRAM politikası, durumlar)
- [x] F3.4 İstem şablonları (`rag_chat@v1`, `@v2a/b/c`, `rag_base@v1`, `general_chat@v1`) + bağlam kurucu
- [x] F3.5 `postprocess` ("yok" tespiti, atıflar, durum)
- [x] F3.6 `services/chat.py` (uçtan uca akış + ölçüm kaydı)
- [x] F3.7 `eval/runners/generation.py` + 3 modelin ölçümü
- [x] F3.8 Testler, walkthrough, `v2-faz3`

### Faz 4: API katmanı
- [x] F4.1 Uygulama fabrikası, hata işleyici, OpenAPI
- [x] F4.2 Rotalar + sohbet SSE
- [x] F4.3 Arka plan işleme kuyruğu
- [x] F4.4 `migrate-v1` (sohbetler + dokümanlar)
- [x] F4.5 Sorgu kaydı + CSV dışa aktarımı
- [x] F4.6 API testleri + `dev-backend.ps1`
- [x] F4.7 Walkthrough, `v2-faz4`

### Faz 5: Frontend temeli, tasarım sistemi, kabuk
- [x] ✅ F5.1 Vite + React 19 + TS + Tailwind v4 iskeleti
- [x] ✅ F5.2 shadcn + liquid-glass kurulumu, vitrin, WebGL bağlam sayımı
- [x] ✅ F5.3 Tasarım belirteçleri, font, arka plan, `components/ui`
- [x] ✅ F5.4 AppShell + yönlendirme
- [x] ✅ F5.5 Topbar + `useScrollDirection` (T1–T8)
- [x] ✅ F5.6 Sidebar (S1–S8)
- [x] ✅ F5.7 API istemcisi (OpenAPI tipleri, SSE)
- [x] ✅ F5.8 Walkthrough, `v2-faz5`

### Faz 6: Sohbet deneyimi
- [x] ✅ F6.1 Sohbet listesi (gruplar, arama, ad değiştirme, indirme, onaylı silme)
- [x] ✅ F6.2 Mesaj görünümü + atıf rozetleri
- [x] ✅ F6.3 Akış, Durdur, Yeniden üret, Kopyala, akıllı kaydırma
- [x] ✅ F6.4 Composer (sürükle-bırak, kapsam, model seçici)
- [x] ✅ F6.5 Boş, "yok" ve hata durumları
- [x] ✅ F6.6 "Kullanılan parçalar" paneli
- [x] ✅ F6.7 Testler + demo adım 1–5, `v2-faz6`

### Faz 7: Dokümanlar ve Laboratuvar
- [x] ✅ F7.1 Dokümanlar sayfası (yükleme, ilerleme, onaylı silme)
- [x] ✅ F7.2 Doküman ayrıntısı (Önizleme, Metin, Parçalar)
- [x] ✅ F7.3 Laboratuvar (skorlar, istem önizlemesi, deney tablosu)
- [x] ✅ F7.4 Testler, walkthrough, `v2-faz7`

### Faz 8: Kalite, performans, erişilebilirlik
- [x] ✅ F8.1 Test kapsamı (çekirdek ≥ %80)
- [x] ✅ F8.2 Hata tatbikatları (kontrollü hata enjeksiyonu)
- [x] ✅ F8.3 Performans bütçesi
- [x] ✅ F8.4 Erişilebilirlik denetimi — otomatik denetim tam; elle tur F9.5'e taşındı (K-26)
- [x] ✅ F8.5 Tam regresyon + `docs/RESULTS.md` — Q2 kök neden Ollama güncellemesi, aynı ortamda v1 = v2 (K-24); BİLGE Q10 (K-25)
- [ ] ⏭ F8.6 (İsteğe bağlı) Playwright — yeni bağımlılık eklenmedi; Chrome duman turu kullanıldı
- [x] ✅ F8.7 `v2-faz8`

### Faz 9: Geçiş, temizlik, teslim
- [x] ✅ F9.1 Üretim modu (FastAPI frontend'i sunar)
- [x] ✅ F9.2 `Baslat.bat` → `scripts/start.ps1`, yedekleme betiği
- [x] ✅ F9.3 Legacy emekliliği ve son klasör düzeni
- [x] ✅ F9.4 Belgeler (README, ARCHITECTURE, walkthrough, demo)
- [x] ✅ F9.5 Temiz kurulum testi + demo provası ×2 (teknik prova ×2 ajan, elle prova ×2 Hasan; K-26 turu dahil)
- [x] ✅ F9.6 `v2.0.0`

### Faz 10: Çok biçimli doküman ve analiz
- [x] ✅ F10.1 Plan, karar kaydı (K-29–K-33), OCR kurulumu, bağımlılıklar
- [x] ✅ F10.2 Biçim okuyucuları + önizleme PDF'i + OCR (`rag/ingestion/formats/`)
- [x] ✅ F10.3 Depolama, şema göçü, servis ve API
- [x] ✅ F10.4 Kalite kapısı (PDF yolu değişmedi) + uç durumlar
- [x] ✅ F10.5 Yorumlu cevap modu (`rag_analysis@v4`, K-34) + ölçüm
- [x] ✅ F10.6 Doküman analizi servisi + sohbette özet niyeti
- [x] ✅ F10.7 Arayüz
- [x] ✅ F10.8 Kapanış (`v2-faz10`, `v2.1.0`)

### Faz 11: Hız ve doğruluk
- [x] ✅ F11.1 Plan, karar kaydı (K-35, K-36), ölçüm temeli (`eval/runners/speed.py`)
- [x] ✅ F11.2 Isınma ve bellekte tutma
- [x] ✅ F11.3 Yükleme hattı (embedding paketi, tekrar eden parça, paralel OCR, SSE iş durumu)
- [x] ✅ F11.4 Analiz hızı
- [x] ✅ F11.5 Önden analiz (arka plan kuyruğu)
- [x] ✅ F11.6 Çok biçimli doğruluk seti + temel ölçüm
- [x] ✅ F11.7 Doğruluk deneyleri (kapılı)
- [x] ✅ F11.8 Kapanış (`v2-faz11`, `v2.2.0`)

### Faz 12: Arayüz ve jüri vitrini
- [x] ✅ F12.1 Uygulama içi kaynak paneli
- [x] ✅ F12.2 Kaynak kartları, kanıt şeridi, atıf parlaması
- [x] ✅ F12.3 Kapsam tek yerde
- [x] ✅ F12.4 Boş sohbet, öneri kartları, her yere bırakma, adım adım durum
- [x] ✅ F12.5 Dokümanlar ızgarası ve bölünmüş ayrıntı
- [x] ✅ F12.6 Laboratuvar alt sekmeleri ve ölçüm panosu
- [x] ✅ F12.7 Cila
- [x] ✅ F12.8 Kapanış (`v2-faz12`, `v2.3.0`)

### Faz 13: ÇÜ mevzuat testi (teslim 28 Aralık 2026)
- [x] ✅ F13.1 Mevzuatı indir + manifest
- [x] ✅ F13.2 Okunabilirlik denetimi
- [x] ✅ F13.3 Soru betiği (Excel → 8B → Excel kopyası)
- [x] ✅ F13.4 Referans cevaplar: 116 taslak; yoruma açık 22 sorudan 21'ini kullanıcı onayladı, P29 açık; 94'ü "kullanıcı kontrol etmedi" işaretli
- [x] ✅ F13.5 Temel ölçüm ve puanlama (82 soru: 37,0/100)
- [x] ✅ F13.6 İyileştirme deneyleri
- [x] ✅ F13.7 Son koşu ve kapanış: saklı 33 soru 34,8 → 69,1

### Faz 14: 8B'nin potansiyeli: hız, arama ve cevap düzeni
- [x] ✅ F14.1 8B bütünüyle GPU'da (IQ4_XS, llama-server), Ollama yedeği, temiz kapanış
- [x] ✅ F14.2 Dense + BM25 + yeniden sıralama, sözlük, birim cezası
- [x] ✅ F14.3 `rag_chat@v4`: örnekli HÜKÜM → DEĞERLENDİRME → CEVAP, hesap denetimi
- [x] ✅ F14.4 Çok turlu sohbet ve talimat koruması
- [x] ✅ F14.5 Ölçüm ve kalite kapısı
- [x] ✅ F14.6 Arayüz: Dayanak, atıflı kaynaklar, bütün dokümanlarla başlama, 8B ve sıcaklık 0
- [x] ✅ F14.7 Kurulum betiği, belgeler, duman testi, belge yükleme hızı
- [x] ✅ F14.8 Tırnak içinde sorulan soru (Hasan'ın denemesinden)

### Faz 15: Sohbet arayüzünün son hâli
- [x] ✅ F15.1 Kaydırma mimarisi, yazı kutusunun yeri, boş sohbet
- [x] ✅ F15.2 Cam merceği olan cevap modu, sade yazı alanı
- [x] ✅ F15.3 Kenar menüsünde sabit "Dosya ekle"
- [x] ✅ F15.4 Kompakt kanıt alanı, ayrı değerlendirme
- [x] ✅ F15.5 Tarayıcı karşılaştırması ve kapanış
- [x] ✅ F15.6 PÖL logosu (kapanıştan sonra, kullanıcı isteği)
- [x] ✅ F15.7 Kenar menüsünde Ayarlar bölümü, listelere yer
- [x] ✅ F15.8 Yükleme ve seçme düğmelerinin adları
- [x] ✅ F15.9 Kenar menüsünde sohbetlere daha çok yer (kullanıcı isteği, K-51)

### Faz 16: Büyük tablolar (Excel ve CSV)
- [x] ✅ F16.1 Paketli vektör yazma, satır sınırı 50.000
- [x] ✅ F16.2 Tablo deposu, büyük tabloda hızlı yükleme
- [x] ✅ F16.3 Tablo sorusu: plan → sorgu → cevap
- [x] ✅ F16.4 Gerçek dosyayla deneme ve kapanış

### Faz 17: Karadelik teması
- [x] ✅ F17.1 Arka plan, logo, simgeler ve renkler (kullanıcı isteği, K-53)

### Faz 18: Senaryo testinin son koşusu ve teslim
- [x] ✅ F18.1 Tam koşu (116 senaryo, 8B, varsayılan ayarlar)
- [x] ✅ F18.2 Puanlama ve 17 Aralık'la karşılaştırma: 70,6 → 70,1
- [x] ✅ F18.3 Excel'in bütün sütunları
- [x] ✅ F18.4 Hasan'ın kontrolü: 24 soru, korelasyon 0,94 (K-60)
- [x] ✅ F18.5 Kapanış (`v2-faz18`)

### Faz 19: Tez hazırlığı
- [x] ✅ F19.1 Tez planı: `docs/tez/TEZ_FAZLARI.md`
- [x] ✅ F19.1b Laboratuvar → Ölçümler ekranının metni (K-59)
- [x] ✅ F19.1c Tez skill'leri: `docs/tez/SKILL_KURULUMU.md` (K-62)
- [ ] ⬜ F19.2 Tezin yazılması (kullanıcının komutuyla)

## ÖLÇÜM TABLOSU (v1 → v2)

Kalite kapıları PLAN §1'de. Her ölçümden sonra ilgili sütun doldurulur.

| Ölçüt | v1 | F2 sonrası | F3 sonrası | F8 (son) |
|---|---|---|---|---|
| Recall@1 / @4 | 0,72 / 0,95 | 0,72 / 0,96 (MRR 0,835) | 0,72 / 0,95 (varsayılan dense'e döndü, K-20) | 0,70 / 0,95 (Ollama 0.40.22; aynı ortamda v1 de 0,70 / 0,95, K-24) |
| Üretim 3B (114) | 91 | | 90 (8B hakem h2; ±2 içinde) | 90 (±2 içinde) |
| Üretim 8B (114) | 97 | | 99 | 98 (dense) |
| Üretim BİLGE (114) | – | | 70 (durmayan 0) | 65 (dense; durmayan 0) |
| Yanlış "yok" 3B | 4–5 | | 4 | 4 |
| "Yok" soruları | 6/6 | | 6/6 | 3B 6/6, 8B 6/6, BİLGE 5/6 (K-25) |
| Devam soruları | 8/10 | arama düzeyi 10/10 (cevap düzeyi F3) | | 9/10 (arama, dense) |
| İlk token 3B (sn) | – | | 0,47 (medyan, sıcak) | 0,50 |
| 112 sayfa işleme (sn) | 19,9 | 14,4 (F1.7'de ölçüldü) | | 15,4 |
| F10.4 (çok biçimli okuma sonrası) | – | R@1/R@4 0,70/0,95, MRR 0,818 (57/57 aynı) | | 112 sayfa 13,5 sn |
| F10.5 yorumlu mod (`rag_analysis@v4`) | – | | 3B "yok" 5/6, atıf %98,8 · 8B "yok" 6/6, atıf %100 | – |
| F10.6 doküman analizi | – | | 112 sayfa: 40 bölüm, 291 sn (3B); önbellekten 4 ms | – |

## AÇIK SORULAR


- Jüri tarihi ne zaman? (ÇÜ mevzuat testinin teslimi 28 Aralık'tan uzadı; yeni tarih?)
- ~~Hocanın gerçek dokümanları geldi mi?~~ Geldi (2026-12-16): Faz 13.

## GÜNLÜK (en yeni en üstte)

### 2026-12-27 · F19.1 Tez başlığı (K-63)
- **Karar:** Hasan başlığı seçti: "Akıllı Doküman Analizi: Yerel Dil Modelleriyle Kaynak Gösteren Soru-Cevap Sistemi". Danışman onayı bekleniyor. Türkçe kapsamı özet ve girişte açıkça yazılır.

### 2026-12-27 · F19.1c Tez skill'leri (K-62, kullanıcı isteği)
- **Yapılan:** find-skills ile Türkçe ve İngilizce arama yapıldı, adayların dosyaları ve güvenlik kayıtları okundu. Dokuz skill `.claude/skills` klasörüne kuruldu; betikler için ayrı `.claude/tez-venv` ortamı açıldı (ikisi de git dışı). Kayıt, kullanım sırası ve kılavuz özeti: `docs/tez/SKILL_KURULUMU.md`.
- **Doğrulama:** kurulan dosyalar incelenen commit'lerle aynı; yeni bir Claude Code oturumu dokuzunu da görüyor. Kaynak doğrulama, BibTeX, diyagram, grafik ve Word → PDF zinciri küçük örneklerle denendi. Denenmeyenler belgede yazılı.
- **Kontroller:** ruff, mypy, 516 backend testi (Ollama ve BİLGE isteyen 9 test atlandı), eslint, tsc, vitest ve build geçti. `check.ps1` yerine aynı komutlar iki parça hâlinde çalıştırıldı. Uygulama kodu ve `data/` değişmedi.
- **Not:** `TEZ_FAZLARI.md` değiştirilmedi. Kılavuzla farkları `SKILL_KURULUMU.md` §6'da.

### 2026-12-27 · F18.4 eki: yazarın 115 puanı ana sonuç oldu (K-61)
- **Yapılan:** Hasan'ın doldurduğu `Kalan 91 puanlandı.xlsx` ile 24 soruluk dosyası birleştirildi. `puan_mevzuat_f18.json`, özet ve teslim tablosunun puan/sonuç sütunları onun puanlarıyla yenilendi; önceki puanlar `on_puan_mevzuat_f18.json`'da (özet dışında hepsi git dışı). Tez planı, README, demo ve faz 18 anlatımı güncellendi.
- **Sonuç:** ortalama 71,1 (ön puan 70,1); 55 Başarılı, 51 Kısmen, 9 Başarısız.
- **Anlatım (Hasan):** önceki koşular yapay zekâ yardımıyla, son koşu yazar tarafından puanlandı. Son koşunun ön puanı olduğu da yazılır; 24 soruluk uyum ona dayanır.
- **Not:** 91 soruda iki puan neredeyse aynı (en büyük fark 5, sınıf 91/91). Hasan puanları kendi değerlendirmesine göre verdiğini bildirdi. Bağımsız uyum yalnız 24 soruyla yazılır.
- **Doğrulama:** 115 puan, çakışma ve eksik yok, P29 puansız. Tabloda yalnız puan (108 hücre) ve sonuç (8 hücre) değişti. Kod değişmedi.

### 2026-12-25 · F18.4 eki: kalan 91 sorunun puanlama dosyası
- **Karar (Hasan):** tezde "bütün senaryoları yazar puanladı" yazılabilsin diye kalan 91 soruyu da kendisi puanlayacak. Bitene kadar mevcut paragraf ve 70,1 geçerli. Bittiğinde tezin ana sonucu Hasan'ın 115 puanından hesaplanır.
- **Doğrulama:** 24 + 91 = 115 soru, çakışma yok, P29 dışarıda, verilmiş puan dosyada yok. Hasan'ın 24'lük dosyasına dokunulmadı.

### 2026-12-25 · F18.4 eki: kalan 74 referansın kontrolü
- **Yapılan:** Hasan'ın isteğiyle, onaysız kalan 74 referans ajan tarafından kaynak belgelerin maddeleriyle karşılaştırıldı: 73'ü doğru, Ö23'te CC notu istisnası (Muafiyet Md. 7/2) eksikti. Ö23 referans dosyasında ve `mevzuat_f18.xlsx` tablosunda tamamlandı (ikisi de git dışı; tabloda iki hücre). Sonuç: `kontrol_referans_74_f18.xlsx` (git dışı).
- **Tez:** puanlama yöntemi paragrafının taslağı `docs/tez/TEZ_FAZLARI.md` §7'ye yazıldı; Hasan okuyacak.
- **Doğrulama:** `referans check` → 116 taslak, 234 alıntı, 0 sorun. Tablo: 115 puan, ortalama 70,1 aynı. Kod değişmedi.

### 2026-12-25 · F18.4 eki: Ö17'nin referansı düzeltildi
- **Yapılan:** Hasan'ın onayıyla Ö17'nin referans cevabı ve dayandığı maddeler (Md. 8/5, 9/1, 9/2) referans dosyasında ve `mevzuat_f18.xlsx` tablosunda düzeltildi (ikisi de git dışı). Tabloda yalnız iki hücre değişti; puan 65, ortalama 70,1 aynı.
- **Doğrulama:** `referans check` → 116 taslak, 233 alıntı, 0 sorun.

### 2026-12-25 · F18.4 eki: 24 sorunun referans kontrolü
- **Yapılan:** Hasan'ın isteğiyle, boş bıraktığı "Referans doğru mu?" kontrolü ajan tarafından yapıldı: 24 referans, kaynak belgelerin ilgili maddeleriyle karşılaştırıldı. 23'ü doğru, Ö17 kısmen hatalı (eşdeğer program şartı yalnız kurumlar arası geçişte).
- **Karar:** Hasan'ın puan dosyasına yazılmadı; sonuç `kontrol_referans_24_f18.xlsx` dosyasında (git dışı). Referans, puan ve teslim tablosu değişmedi. Kullanıcı onayı sayılmaz: 94 onaysız referans sayısı aynı.
- **Doğrulama:** `referans check` → 116 taslak, 230 alıntı, 0 sorun. Yalnız belgeler değişti.

### 2026-12-25 · F18.4–F18.5 Puan kontrolü ve kapanış (`v2-faz18`)
- **Sonuç:** Hasan 24 soruyu ayrıca puanladı: ortalama 79,8 (mevcut 74,3), korelasyon 0,94, ortalama fark +5,5, sınıf uyumu 16/24 (κ 0,41). Toplam 70,1 değişmedi. Ayrıntı: `eval/results/F18_sonuc.md`.
- **Teyit:** Hasan puanlarken mevcut puanlara bakmadığını bildirdi; tezde "mevcut puanlar görülmeden" yazılabilir.
- **Sınırlılık:** "Referans doğru mu?" sütunu 24 satırda da boş; 94 referans onaysız, P29 puansız kalır. Kontrolü yapan projenin sahibi.
- **Doğrulama:** `scripts\check.ps1` yeşil (ruff, mypy, pytest, eslint, tsc, Vitest, derleme); ilk JS 271.952 / 300.000 bayt. Bu adımda yalnız belgeler değişti; betik, `v2-faz18` etiketinden hemen sonra çalıştırıldı.

### 2026-12-25 · F19.1b Laboratuvar ölçüm ekranı (K-59)
- **Yapılan:** "v1" yazıları kalktı. Eskimiş sayılar güncellendi: kapsam %94, 112 sayfa 6–10 sn (H1 artık "Sınırda"), mevzuat cevabı 12,6 sn. `experiments.csv` değişmedi; ham deney tablosunda eski ayar adları durur. ARCHITECTURE'da kapsam ve not şablonu düzeltildi.
- **Doğrulama:** başsız Chrome'da ekran açıldı, kartlarda "v1" yok. ruff ve mypy bu oturumda, Python kodu değişmeden önce geçti; pytest 516, Vitest 75, eslint, tsc ve derleme değişiklikten sonra geçti.

### 2026-12-25 · F19.1 README ve demo senaryosu (kullanıcı isteği)
- **Yapılan:** README'den v1 karşılaştırması çıktı, sonuçlar temel yapılandırma ↔ son hâl oldu. Demo senaryosu bugünkü uygulamaya göre baştan yazıldı (varsayılan 8B, üç bölümlü cevap, tablo sorusu, mevzuat testi). Tez planına yapay zekâ beyanı taslağı eklendi.
- **Doğrulama:** demo soruları gerçek uygulamada denendi (geçici veri, 8123; süreç kapandı, GPU boş): sıcak 8B'de cevap 6–12 sn, 3B'den sonra 8B'ye dönüş 23 sn, 112 sayfa 9,8 / 9,1 / 6,2 sn.
- **Bulgu (düzeltilmedi, K-56):** "Kıdem tazminatı nasıl hesaplanır?" iki dokümanlı kapsamda net "yok" almıyor. "Toplam satış tutarı en yüksek bölge hangisi?" bölge toplamı yerine tek satırın en yükseğini verdi. İkisi de senaryoda yok. Laboratuvar → Ölçümler ekranında hâlâ "v1" yazıyor.

### 2026-12-25 · F19.1 Tez planı (K-58)
- **Yapılan:** `docs/tez/TEZ_FAZLARI.md`: projenin son hâli 7 konu aşamasında; yazım kuralları, karşılaştırılan seçenekler, kullanılacak sayılar, sınırlılıklar. `AGENTS.md`'ye tez kuralı eklendi. PLAN'ın eski fazları değişmedi.
- **Bulgu:** `app/rag` + `app/services` kapsamı bugün %94 (README ve ARCHITECTURE'daki %97, F8 ölçümü). 112 sayfalık yükleme süresi özet belgede 5,9 sn, `speed/f14_hiz.json`'da 2,4 sn. `Demo_Senaryosu.md` eski ayarları anlatıyor (500 karakter, varsayılan 3B). Hakem kalibrasyonunda kullanılan 456 puan bağımsız insan puanı değil; tezde "elle" denmez.
- **Doğrulama:** pytest 525 (Ollama ve BİLGE testleri dahil), Vitest 75.

### 2026-12-25 · F18.3 Teslim tablosunun notları (K-57)
- **Yapılan:** Notlar sütunu yalnız puanın neden kırıldığını yazar; Kılavuz notu puan eşiklerini anlatır. Sonuç belgelerindeki puanlama notları kısaldı. Teslim tarihi uzadı.
- **Doğrulama:** tablo yeniden yazıldı, puanlar aynı (0 fark). ruff, mypy ve ilgili 10 test geçti.

### 2026-12-25 · F18.1–F18.3 Son koşu, puanlama ve teslim tablosu (K-56)
- **Sonuç:** 116 senaryo / 128 mesaj, 0 hata, 29,8 dk. 115 soruda ortalama **70,1** (17 Aralık: 70,6); 49 Başarılı, 57 Kısmen, 9 Başarısız. 102 senaryonun cevabı birebir aynı; değişen 14'ün 2'si yükseldi, 8'i düştü. Ayrıntı: `eval/results/F18_sonuc.md`.
- **Yapılan:** `puan excel` referans, kaynak, madde, sonuç, puan ve notları da yazar; Kılavuz sayfasına puan eşikleri eklenir. `puan kontrol` puanlara bakmadan seçilmiş 24 soruluk kontrol tablosu üretir.
- **Kalan:** puanların bağımsız kontrolü sonraya kaldı.
- **Sınırlılık:** puanlama kör değildi; aynı kalan cevaplarda eski puan korundu. P29 puansız, 94 referans onaysız.
- **Doğrulama:** Excel ile puan dosyası karşılaştırıldı, 0 uyuşmazlık; hocanın dosyasının özeti (SHA-256) değişmedi. `check.ps1`'in sekiz kontrolü ayrı ayrı çalıştırıldı, hepsi geçti (pytest 516). Kılavuz notu bundan sonra eklendi; ruff, mypy ve ilgili 10 test yinelendi.

### 2026-12-24 · F17.1 Bulanıklıksız arka plan (K-55)
- **Yapılan:** Hasan'ın gönderdiği 2944×1752 fotoğraf tam çözünürlükte kullanıldı (WebP, 190 KB); bulanıklık kalktı, örtünün sağ ucu 0,76 → 0,78.
- **Doğrulama:** başsız Chrome, geçici veri kopyası ve örnek sohbet: üç sayfa, 1536 (%125 ölçek), 1920 ve 390 px. Görünen yazılarda en düşük kontrast 4,53:1 (satır içi atıf numarası, 1920 px). Ruff, mypy, pytest 514, ESLint, tsc, Vitest 75 ve derleme bütçesi geçti.

### 2026-12-24 · F17.1 Boş sohbetteki alt yazı kaldırıldı (kullanıcı isteği)
- **Yapılan:** "Belgelerin sende kalır, cevaplar PÖL'den gelir." cümlesi boş sohbet ekranından kaldırıldı; logo ve "Parçala · Özümse · Lafa dök" kaldı. Kullanılmayan metin ve stil silindi, test güncellendi.
- **Doğrulama:** `check.ps1`'in kontrolleri geçti.

### 2026-12-24 · F17.1 Daha keskin arka plan (K-54)
- **Yapılan:** Hasan'ın gönderdiği yeni karadelik fotoğrafı (1672×941; pakette 217 KB) ve 1,5 px bulanıklık (önce 4 px). Örtü aynı.
- **Doğrulama:** başsız Chrome, geçici veri kopyası: üç sayfa, örnek sohbet, komut paleti, 390 px. En düşük kontrast 4,81:1 (satır içi atıf numarası). `check.ps1`'in kontrolleri geçti.

### 2026-12-24 · F17.1 Masaüstü kısayolunun simgesi (düzeltme)
- **Hata:** kısayol yeni `favicon.ico`'yu gösterdiği hâlde Windows simge önbelleğindeki yeşil simge göründü.
- **Yapılan:** aynı simge `frontend/public/pol-baslat.ico` adıyla eklendi, kısayol ona bağlandı; README güncellendi. Windows'un kısayol için verdiği simge okundu: yeni logo.

### 2026-12-24 · F17.1 Eski logoların önbellekte kalması (düzeltme)
- **Hata:** tema değişti ama Hasan'ın ekranında logolar ve sekme simgesi yeşil kaldı. Dosyalar yeniydi; `public/` kökündeki dosyalar adları değişmeden ve `Cache-Control` başlığı olmadan sunulduğu için Chrome eski kopyayı kullandı.
- **Yapılan:** logo adresleri `lib/brand.ts`'te toplandı ve `?v=2` sürümü aldı. `api/frontend.py` kök dosyaları `no-cache` ile sunar; test eklendi.
- **Doğrulama:** eski kopyanın adresi artık istenmiyor; başlık ve ekran tarayıcıda denetlendi. `check.ps1`'in kontrolleri geçti.

### 2026-12-24 · F17.1 Karadelik teması
- **Yapılan:** Hasan'ın üç görseli uygulandı (K-53). Arka plan `karadelik.webp` (151 KB; özgünü `karadelik.png`), bulanıklık aynı (4 px), örtü yeni resme göre ayarlandı. `pol-logo.png` yeni logodan, koyu zemini saydamlığa çevrilerek ve eski dosyayla aynı ölçüde (1188×606) üretildi. `favicon.ico` yeni Başlat simgesi (16–256 px, 7 boyut). Kenar menüsü logosu, simge ve sekme simgesinin (SVG) yalnız renkleri değişti; dosya değişince geçersizleşen C2PA imzaları çıkarıldı. Bütün yeşil tonlar `tokens.css`, `glass.css`, `global.css` ve iki `ui/` sarmalayıcısında bakır karşılıklarına çevrildi; satıcı kodu değişmedi.
- **Karar:** "hazır / geçti" işaretleri ve üniversite amblemi yeşil kaldı. Kampüs fotoğrafı `assets/brand/`'de duruyor, pakete girmiyor.
- **Doğrulama:** başsız Chrome, geçici veri kopyası: üç sayfa, örnek sohbet ve açık kanıt alanı, komut paleti, 390 px. Yazıların arkasındaki gerçek piksellerle en düşük kontrast 4,76:1 (satır içi atıf numarası). Grafik renkleri dataviz doğrulayıcısından geçti. Ruff, mypy, pytest 514, ESLint, tsc, Vitest 75 ve derleme bütçesi geçti.

### 2026-12-24 · F16.4 Gerçek dosyayla deneme ve kapanış
- **Doğrulama:** uygulama geçici veri klasörü ve 8123 portuyla açıldı. Güneş paneli dosyası ile bir yönerge PDF'i birlikte 20,6 sn'de hazır. Tablo soruları 2,5–3,4 sn, devam sorusu ("Peki yalnız T2 tabberında?") doğru; iki belgeli kapsamda yönerge sorusu olağan aramayla cevaplandı. Cevaplardaki sayılar bağımsız SQLite kopyasıyla aynı. `check.ps1`'in kontrolleri geçti: pytest 514, vitest, derleme.
- **Bulgu:** "E1 olayı nedir?" (olağan arama) olayı doğru anlattı ama EL-MC ile EL-KH kodlarının adlarını yer değiştirdi. Tablo yolunun hatası değil, 8B'nin metin cevabı; düzeltilmedi.

### 2026-12-24 · F16.3 Tablo sorusu: plan → sorgu → cevap
- **Yapılan:** `rag/tables/` ve `services/tables.py`. Model işlem, sütun ve filtre seçer; çıktısı tablonun sütunlarından üretilen GBNF ile sınırlı; SQL'i kod kurar. Cevabın altında "Hesap: …" satırı koşulu gösterir. Plan çıkmazsa ya da bozuksa soru olağan aramaya gider.
- **Ölçüm (8B, gerçek dosya, beklenen elle yazılmış SQL):** ilk koşularda geliştirme 27/30, kontrol 17/20, son set 13/15. **Tarafsız sayı 13/15'tir** (o âna kadar görülmemiş sorular). Yanlışlara bakılarak yapılan düzeltmelerden sonra 65 sorunun 63'ü (29/30, 19/20, 15/15); sonra eklenen son kural bir soruyu daha düzeltti (uygulamada denendi, setler yeniden koşulmadı). Kalan yanlış: "Hangi günde üretim en düşük olmuş?". Soru başına ~2–4 sn.
- **Mevzuat yolu:** karışık kapsamda tablo planı 116 senaryonun 1'inde, 63'lük setin 0'ında soruluyor. 41 tablo sorusunun 4'ü karışık kapsamda tanınmıyor (yalnız tablo seçiliyken sorun yok). 116 senaryonun cevapları yeniden ölçülmedi. 3B ile ölçüm yapılmadı.

### 2026-12-24 · F16.2 Tablo deposu, büyük tabloda hızlı yükleme
- **Yapılan:** 25 satırdan uzun tablolar `<kimlik>.tables.db`'ye (SQLite) yazılır. 1000 satırdan uzunsa satırlar vektöre çevrilmez; sütun özeti aranır, önizleme ilk 1000 satırdır. Yeni bağımlılık ve şema değişikliği yok.
- **Doğrulama:** gerçek dosya 17–21 sn'de yüklendi (27 sayfa, 14 parça); 41.570 satırın hepsi sorgulanıyor. Testler: büyük, orta ve kısa tablo, yeniden indeksleme, silme.
- **Not:** F16.2 ve F16.3 aynı dosyalara dokunduğu için tek commit'te.

### 2026-12-24 · F16.1 Büyük dosyaların vektörleri paket paket yazılıyor
- **Neden:** `Güneş Paneli Kalite Verisi Genişletilmiş.xlsx` yüklenemiyordu: 6488 parça tek seferde yazılıyordu, Chroma'nın sınırı 5461. Satır sınırı da 41.570 satırın 21.570'ini atıyordu.
- **Yapılan:** `VectorStore.add` parçaları `max_batch_size`'lık paketlerle yazar. `table_max_rows` 20.000 → 50.000.
- **Doğrulama:** hata geçici klasörde aynen yeniden üretildi; 6488 parça iki pakette yazıldı. Gerçek dosyada bütün satırlar okunuyor (1041 sayfa, 13.507 parça, 12,4 sn; vektörler rastgele, embedding çalıştırılmadı). 5471 parçalık yeni test. `check.ps1`'in kontrolleri geçti.

### 2026-12-24 · F15.9 Kenar menüsünde sohbetlere daha çok yer
- **Yapılan:** Hasan'ın isteği: sohbet bölümü büyüsün, Kütüphane küçülsün (K-51). `global.css`: Sohbetler'in üst sınırı %46 → %60; Kütüphane'nin korunan temel yüksekliği `--library-four` 252 px → `--library-base` 152 px (başlık + iki doküman). Yer daralınca yine önce Sohbetler kısalır; sohbet azsa boş yer Kütüphane'ye geçer. Yalnız CSS, bileşen değişmedi.
- **Doğrulama:** başsız Chrome, kütüphanenin geçici kopyası (53 doküman), ayarlar kapalı, 12 sohbet. Sohbetler / Kütüphane yüksekliği (tam görünen satır), önce → sonra: 1920×940 272 (4) / 307 (5) → 354 (6) / 224 (3); 1536×730 116 (1) / 252 (3) → 216 (3) / 152 (2); 1536×700 86 (0) / 252 (3) → 186 (2) / 152 (2); 1366×620 70 (0) / 208 (3) → 126 (1) / 152 (2). 2 sohbetle 1920×940'ta Kütüphane 430 px (7 doküman). Hiçbir boyda menü bütünüyle kaymıyor, Yükle düğmesi görünür. `check.ps1` sekiz kontrol yeşil.

### 2026-12-21 · F15.8 Yükleme ve seçme düğmelerinin adları
- **Yapılan:** Kütüphane başlığındaki "Dosya ekle" → "Yükle"; yazı kutusundaki "Dosya ekle" → "Sohbete yükle"; "Doküman ekle" / "Doküman seç" → "Kütüphaneden seç". Davranış değişmedi. Üç düğme de kaldı (Hasan'ın onayı): iki yükleme düğmesinin farkı, ikincisinin dosyayı sohbetin kapsamına da eklemesi. README güncellendi.
- **Doğrulama:** başsız Chrome, 1536, 768, 660 ve 390 px: yazı kutusundan taşan düğme yok, eski adlar sayfada yok; araç satırının yüksekliği 768–1024 px arasında eski adla aynı. ruff, mypy, pytest 483, eslint, tsc, vitest 75, derleme geçti.

### 2026-12-21 · F15.7 Kenar menüsünde Ayarlar bölümü
- **Yapılan:** Model ve Yaratıcılık "Ayarlar" altında; her açılışta kapalı, kapalıyken seçili model ve durum noktası görünür. Logo 140 → 130 px. Kütüphane'nin temel yüksekliği dört doküman (`--library-four`); yer daralınca önce Sohbetler kısalır, hiç sohbet yoksa bölüm yazısı kadar yer tutar. Doküman satırı 52 → 50 px.
- **Doğrulama:** başsız Chrome, kütüphanenin geçici kopyası, ayarlar kapalı. Tam görünen doküman (sohbetsiz / 10 sohbetle): 1920×940 9 / 5, 1536×730 5 / 4, 1536×700 4 / 4. Ayarlar açıkken 1536×730'da 2 / 1. Yaratıcılık ve model değişimi kaydediliyor. ruff, mypy, pytest 483, eslint, tsc, vitest 75, derleme geçti.

### 2026-12-21 · F15.6 PÖL logosu
- **Yapılan:** Uygulamanın adı PÖL (K-50). Beş logo dosyası `frontend/public/` içinde, kaynağıyla bayt bayt aynı. Kenar menüsü: üstte logo ve soluk "Akıllı Doküman Analizi", altta üniversite amblemi ve imza; daraltılmışta yalnız simge. Cevap başlığı "PÖL" ve 22 px simge. Boş sohbet: büyük logo ve iki satır yazı. Sekme simgesi SVG, yedeği ICO; başlık aynı. Kullanılmayan `AnalysisMark.tsx` ve stilleri silindi.
- **Doğrulama:** başsız Chrome, kütüphanenin geçici kopyası, 53 doküman: 1536×730 (açık/kapalı menü, boş/dolu sohbet, Dokümanlar), 1024×560, 390×844. Logo 140×72, simge 32 ve 22 px, büyük logo 380 px (telefonda 342); yatay taşma yok, dış istek 0. Gerçek 8B sorusu: karşılama 0,2 sn'de kayboldu. `check.ps1`'in 8 kontrolü ayrı ayrı çalıştırıldı, hepsi geçti (pytest 483, vitest 74); ilk JS 271,7 KB.
- **Bulgu (yapılmadı):** 390 px'te açılan menüde kaydırma çubukları var. Cam yüzeyin tuvali 19 px taşıyor; logo ve imza çıkarılınca da sürüyor.

### 2026-12-21 · F15.5 Tarayıcı karşılaştırması ve kapanış (`v2-faz15`)
- **Doğrulama:** gerçek Chrome (başsız), kütüphanenin geçici kopyası, 53 doküman. Gerçek 8B ile bir soru: akış boyunca sona uzaklık 0 px, mesaj alanı yazı kutusunun üstünde. Kaydırma, "En sona git", topbar, çok satırlı yazı, atıf ipucu, kaynak paneli, dosya bırakma, klavye ve hareket azaltma geçti. Uzun sohbette kaydırma 143 kare/sn. 390×844 telefon boyunda yatay taşma yok. `check.ps1` 8/8; ilk JS 271,5 KB (sınır 300).
- **Düzeltilen eski hata:** başka sekmeden sohbete dönünce konum korunmuyor, sona atlıyordu (T6).
- **Denenmedi:** gerçek telefon, Firefox ve Safari. 200 % yakınlaştırmada (768×365) boş sohbet 57 px kayıyor; içerik erişilebilir kalsın diye bilerek bırakıldı.

### 2026-12-21 · F15.4 Kompakt kanıt alanı
- **Yapılan:** `Evidence.tsx` (eski `SourcesPanel.tsx`): kapalıyken iki ince satır. Değerlendirme mavimsi, kaynaklar yeşil kapsül; ilk iki kaynağın dosya ve sayfası açıkta. Model · süre satırı ilk token, parça sayısı ve arama metnini açıyor. Yorumlu modun "Değerlendirme" paragrafı ayrı kartta. Model adı `shortName` ile kısa ("daha doğru" yok); kimlik ve kayıt defteri aynı.
- **Doğrulama:** Chrome, 1536×730, aynı mesaj: cevabın altındaki kanıt alanı 264 → 89 px (−%66), eylem düğmeleri dahil 329 → 107 px (−%67). Alıntı, skor, öbür parçalar, PDF paneli ve arama metni açılınca yerinde. vitest 74/74.

### 2026-12-21 · F15.3 Kenar menüsünde sabit "Dosya ekle"
- **Yapılan:** "Dosya ekle" Kütüphane başlığının yanında. Sohbetler ve Kütüphane yüksekliği paylaşıyor; başlıklar sabit, yalnız kendi listeleri kayıyor. Süren ve yeni başarısız yüklemeler listenin başında. Kısa pencerede menü sıkışıyor. Ray ve çekmece aynı.
- **Doğrulama:** Chrome, 53 doküman: düğme 1920×960'tan 1024×487'ye her boyda ve listeler kaydırılınca görünür. vitest 72/72.
- **Bulgu (yapılmadı, backend):** `Güneş Paneli Kalite Verisi Genişletilmiş.xlsx` iki kez yüklenemedi: 6488 parça tek seferde Chroma'ya yazılıyor, sınır 5461 (`data/logs/app.log`, 17 Aralık). Yazma paketlere bölünmeli.

### 2026-12-21 · F15.2 Cam mercekli cevap modu, sade boş sohbet
- **Yapılan:** `components/ui/Segmented`: satıcının `GlassLens` merceği (topbar'daki ile aynı) seçimler arasında akıyor. Hazır `GlassTabs` kullanılmadı: kapalı durum ve seçenek ipucu desteklemiyor. Doküman ve soru öneri kartları ile "Sorunu yaz…" satırı kalktı; kütüphane boşken bırakma alanı duruyor. Ekran okuyucu etiketleri aynı.
- **Doğrulama:** Chrome: WebGL bağlamı 2 (değişmedi, sınır 4), WebGL kapalıyken kapsül görünüyor, ok tuşu seçimi değiştiriyor. Boş sohbette taşma 1536×730, 1229×584, 1024×487 ve 390×844'te 0 px. vitest 71/71 (öneri kartlarının 3 testi kalktı, 1 test eklendi).

### 2026-12-21 · F15.1 Sohbet kaydırma mimarisi (K-49)
- **Neden:** Yazı kutusu, mesajlarla aynı kaydırma kutusunda `sticky` duruyordu. Altındaki 92 px'lik boşluktan mesajlar görünüyor, boş sohbet 250 px taşıyordu.
- **Yapılan:** Mesajlar kendi kaydırma kutusunda; yazı kutusu onun altında kardeş satır. `AppShell` kaydırma kutusunu ref yerine durum olarak tutuyor (sohbette kutu, sayfa tembel yüklendikten sonra oluşuyor). Uyarı ve imza kutunun altında tek satır. `useChatScroll` yazı kutusu büyüyünce de son mesajı izliyor.
- **Doğrulama:** gerçek Chrome, 1536×730: yazı kutusunun altındaki boşluk 92 → 40 px (içinde uyarı satırı); mesaj alanı yazı kutusunun üstünde bitiyor. tsc, eslint, vitest 73/73.

### 2026-12-17 · F14.8 Tırnak içinde sorulan soru
- **Bulgu (Hasan, uygulamada):** "Genel not ortalamam 1,85. Üst sınıftan ders alabilir miyim?" tırnak içinde yapıştırılınca model doğru maddenin yanlış cümlesini aldı (GNO 2,00; doğrusu 3,00). Tırnak aramada alt sıradaki parçaları ve modelin seçtiği alıntıyı değiştiriyor.
- **Yapılan:** Sorunun tamamını saran tırnaklar `ChatService`'te atılıyor (`without_outer_quotes`). Yapay zekâ uyarısının zemini koyulaştırıldı; arkasından kaynak kartının yazısı görünüyordu.
- **Doğrulama:** kütüphanenin geçici kopyası ve gerçek 8B ile: tırnaklı soru önce 2/2 yanlış, düzeltmeyle doğru; tırnaksız hâli ve beş başka söyleyişi 6/6 doğru.
- **Sınırlılık:** 8B bir maddede yan yana duran iki kuralı karıştırabiliyor; bu düzeltme yalnız tırnağın etkisini giderir.

### 2026-12-17 · F14.7 GPU'da belge yükleme arama kapısından geçti
- **Neden:** K-48'den sonra eski aramanın iki eşdeğerlik testi kaldı (dense R@1 0,72 → 0,70): GPU'nun yuvarlama farkı bir sorunun sırasını değiştiriyor. Testler CPU'ya sabitlendi; varsayılan arama ayrıca ölçüldü.
- **Doğrulama:** varsayılan arama, belgeler GPU'da gömülü: 63'lük set R@1/R@4/MRR 0,95 / 0,98 / 0,965, çok biçimli 0,97 / 1,00 / 0,984; ikisi de CPU ile aynı (`f14_7_gpu_63`, `f14_7_gpu_cok_bicim`). Üç eşdeğerlik testi geçti.
- **Sınırlılık:** Alt sıralardaki parçaların yeri bazı sorularda değişiyor. 116 soruluk mevzuat puanı CPU'da gömülmüş belgelerle alındı, GPU ile yinelenmedi.

### 2026-12-17 · F14.5, F14.7, F13.7 Son ölçüm, belge yükleme hızı, kapanış (K-47, K-48)
- **Sonuç:** ÇÜ mevzuat testi, saklı 33 soru **34,8 → 69,1**; geliştirme 82 soru 37,0 → 71,2; cevap süresi ortancası 12,9 sn (F13.6: 27,7). Belgede varken "yok" 36 → 0 soru. Üretim kapısı 8B 98 → 111/114, 3B 90 → 101/114, ikisinde de "yok" 6/6. Ayrıntı: `eval/results/F14_sonuc.md`.
- **Yapılan:** (1) İstem genel amaçlı yapıldı, "yok" örneği eklendi; önceki metin ders notlarında yanlış "yok" ürettiriyordu. (2) Alıntılar kodla denetleniyor: uydurma alıntıda cevap yeniden yazdırılıyor, yanlış kaynak numarası düzeltiliyor. (3) 3B kendi istemiyle çalışıyor. (4) Döngü durdurucu: A08'de model yüzlerce satır `---` yazmıştı. Döngü gidince bu kez sahte onay yazısı yazdı; resmî belge isteklerine uyarı eklendi. (5) Hız yeniden ölçülünce belge yüklemenin 6 kat yavaşladığı görüldü (embedding CPU'ya alınmıştı); yükleme sırasında GPU kullanılıyor: 53 belge 350 → 42 sn.
- **Hata:** Saklı sorulardan P29, iyileştirme sırasında yanlışlıkla çalıştırılıp okundu. Hiçbir değişiklik ona göre yapılmadı; saklı puan P29'suz verildi. `senaryo run --ids` artık saklı soruyu reddediyor.
- **Gerileyenler:** çok biçimli set 8B 62 → 59, 3B 59 → 56; 3B ilk kelime 0,46 → 1,1 sn; küçük Word dosyası 2,3 → 7,9 sn; açılıştan sonra ilk soru 8B ile 9,4 sn (önce 3B ile 0,7).
- **Sınırlılık:** puanlar bağımsız doğrulanmadı. Yaklaşık beş cevaptan biri yanlış bilgi içeriyor; nedeni çoğunlukla arama değil, 8B'nin metni yanlış yorumlaması.
- **Doğrulama:** `scripts\check.ps1` 8/8; 478 Python, 73 arayüz testi. Duman testi (8010, geçici veri): yükleme, üç model, iki sekme, durdurma, temiz kapanış. Son kodla yinelendi: 8B cevap yazarken iki büyük belge 11,7 sn'de yüklendi, cevap kesilmedi, kapanışta GPU boşaldı.

### 2026-12-17 · F14.5 [yarım] Arama kapısı, istem düzeltmesi, model geçişi güvenliği
- **Ne yapıldı:** (1) `rag_chat@v4`'e "hüküm neyin kuralıysa yalnız ona uygulanır" maddesi; bölüm sınırları genişletildi. (2) Arama ölçümleri yeni hatla alındı. (3) `ModelManager`: süren bir cevap bitmeden başka modele geçilmiyor. Önceden ikinci sekmede başka model seçmek süren cevabı ya da analizi yarıda kesiyordu. Çöken sunucu da sonraki soruda yeniden açılıyor. (4) README, ARCHITECTURE, AGENTS, eval/README yeni hatta göre yazıldı.
- **Doğrulama:** 63'lük set R@1 0,70 → **0,95**, R@4 0,95 → **0,98**, MRR 0,818 → 0,965. Çok biçimli set R@4 1,00. Devam soruları 9/10 → **10/10**. İstem düzeltmesi 24 zayıf geliştirme sorusunun 14'ünü iyileştirdi, 4'ünü geriletti. Bu sorular en zayıflardan seçildiği için kazancın bir kısmı şans olabilir. `check.ps1` 8/8.
- **Kalan:** Üretim ölçümleri (8B, çok biçimli 8B, 3B, BİLGE) ve hakem puanı.

### 2026-12-17 · F14.1–F14.4, F14.6 Hattın yeniden kurulması
- **Yapılan:** Kullanıcının tam yetkisiyle bütün hat incelendi. 8B, IQ4_XS GGUF ile llama-server'da bütünüyle GPU'da (açılmazsa Ollama'ya döner); embedding CPU'da. Arama: dense 40 + BM25 40 → 50 aday → `bge-reranker-v2-m3` → birim ve belge düzeltmesi. `rag_chat@v4`: üç örnek + GBNF; kullanıcı yalnız CEVAP'ı görür, gerisi "Dayanak"ta. Değerlendirmedeki yanlış hesap kodla yakalanır, cevap doğrusuyla yeniden yazılır. Sohbette önceki sözler aramaya ve isteme girer.
- **Arayüzde bulunan üç sorun:** (1) varsayılan model hâlâ 3B'ydi; (2) sıcaklık 0,3 gidiyordu, ölçümler 0 ile yapılıyordu; (3) yeni sohbet dokümansız açılıyordu ve "hepsini seç" yoktu. Üçü de düzeltildi; tarayıcıdaki eski tercihler bir kez yenilenir.
- **Ölçüm (82 geliştirme sorusu, uygulamanın kendisi, `f14_uyg`):** 67,0 → **69,4** puan; cevap süresi ortancası 27,7 → **12,7 sn**. Puanlar bağımsız doğrulanmadı. Kalan kayıp çoğunlukla okuma hatası: doğru madde modelin önünde olduğu hâlde yanlış yorumlanıyor.
- **Doğrulama:** `scripts\check.ps1` 8/8; 441 Python, 73 arayüz testi.
- **Commit:** `F14.1–F14.4, F14.6: 8B GPU'da, yeniden sıralamalı arama, örnekli istem, arayüz`

### 2026-12-16 · F13.6 İyileştirme deneyleri: mevzuat ayar takımı (K-42, K-43)
- **Sonuç** (82 geliştirme sorusu, 8B): ortalama **37,0 → 67,0**; Başarılı 11 → 30, Başarısız 41 → 12; belgede varken "yok" 27 → 1; kaynak numarası taşıyan cevap 0 → 85/91. Saklı 34 soruya bakılmadı.
- **Yapılan:** `ArticleChunker` (madde başlıklı parçalar), `embeddinggemma` önekleri ve başlıklı embedding metni, yürürlükten kalkmış belge filtresi (`retrieval/superseded.py`), modele göre parça sayısı ve istem (`ADA_TOP_K_8B`, `ADA_PROMPT_CHAT_8B`), `rag_chat@v3`, 8B için GPU katman ayarı.
- **Kapı (§5.4):** arama geçti (R@4 0,95 → 1,00). Üretim geçmedi: 3B 90 → 84, "yok" 5/6; 8B 98 → 105 ama "yok" 4/6, çok biçimli 62 → 56. **Varsayılanlar değişmedi**; ayarlar `.env.example`'da isteğe bağlı takım.
- **Bedel:** cevap süresi medyanı 6,6 → 27,7 sn; "yanlış bilgi" sayılan soru 11 → 21. Çok turlu (21,7) ve kandırmaca (65,7 → 60,3) iyileşmedi.
- **Sınırlılık:** puanlama kör değil; istem bu 82 soruya bakılarak yazıldı. Tarafsız sonuç F13.7'de saklı sorulardan gelecek.
- **Sorun:** 28 GPU katmanı uzun koşuda belleği taşırdı (CUDA out of memory). Makinedeki `.env` 24'e indirildi.
- **Doğrulama:** `scripts\check.ps1` 8/8 OK; gerçek model testleri (`ollama or bilge`) 9/9; `experiments.csv` ve `runs/f13_6_*`. Ayrıntı: `eval/results/F13_6_iyilestirme.md`.

### 2026-12-16 · F13.4–F13.5 Kullanıcı onayı, saklı sorular ve temel puan
- **Onay:** Yoruma açık 22 soru kullanıcıyla tek tek geçildi: 21 onay, P29 "emin değilim" (hocaya sorulacak: kadrolu öğretim görevlisinin fakültede ders vermesinde doktora şartı). Ö30'dan yorum, Ö55'ten belge örnekleri çıkarıldı. Kalan 94 taslağı kullanıcı kontrol etmedi. Onaylar referans JSON'larının `onay` alanında.
- **Saklı sorular:** 34 soru `datasets/mevzuat/sakli.csv`'ye ayrıldı (P 10, Ö 17, R 3, MT 1, A 3; tohum 13). Önceden cevabı okunanlar aday dışı. Sınırlılık: koşudaki "yok" diyenlerin listesi ayrımdan önce görülmüştü; saklı cevapların metni okunmadı.
- **Puan `mevzuat_temel`** (82 soru): ortalama **37,0**; 11 Başarılı, 30 Kısmen, 41 Başarısız. P 29,8 · Ö 36,7 · R 41,4 · MT 21,7 · A 65,7. Ölçütler `eval/README.md`'de.
- **Nedenler:** Kayıp puanın yarısı (2585/5065) yanlış "yok": 27 soru. Bunların 11'inde doğru sayfa modele hiç gitmedi (arama), 16'sında gitti ya da kısmen gitti; Ö12 ve P33'te cevabın tam metni önündeydi ama yine "yok" dedi (istem/model). Yanlış bilgi 11, eksik 19, başka konunun hükmü 6 soru.
- **Doğrulama:** 4 yeni test; `scripts\check.ps1` yeşil. Özet: `eval/results/mevzuat/ozet_mevzuat_temel.md`.
- **Commit:** `F13.5: temel ölçüm ve puanlama`

### 2026-12-16 · F13.4 [yarım] Öğrenci ve karma referans taslakları
- **Yapılan:** Öğrenci (58) ve R/MT/A (24) taslakları; üç grup için onay tablosu. Taslaklar yalnız belgelerden yazıldı. Alıntısı zayıf olan ya da notlardan yazılan öğrenci taslakları asıl metinle yeniden karşılaştırıldı, sapan ifadeler düzeltildi (ör. Ö05, Ö20, Ö29, Ö40, Ö46, Ö47).
- **Belgelerde cevap durumu (116):** 97 Evet, 9 Kısmen (P08, P14, P26, Ö25, Ö43, Ö55, Ö58, R02, R10), 10 Hayır (P34, R08, R09 ve A grubundan 7 davranış sorusu).
- **Bulgu:** Öğrenci sorularındaki 18 "dokümanda yok" cevabından 16'sının cevabı belgelerde var, ikisi (Ö25, Ö43) kısmi. Personeldeki 9 ile birlikte 92 sorunun 25'i yalnız bu yüzden kayıp → F13.6'da ilk bakılacak yer arama ve "yok" kararı.
- **Kütüphanede olmayan kaynaklar:** 2021 Lisansüstü Yönetmeliği, YÖK not dönüşüm tablosu, bölümlerin staj ilkeleri, 2547 sayılı Kanun. İlgili taslaklarda not düşüldü.
- **Doğrulama:** `referans check` → 116 taslak, 230 alıntı, 0 sorun. Alıntı denetimi sözün belgede geçtiğini gösterir, yorumun doğruluğunu değil; onu kullanıcı onayı tamamlar.
- **Kalan:** Kullanıcı onayı.
- **Commit:** `F13.4 [yarım]: öğrenci ve karma referans taslakları`

### 2026-12-16 · F13.4 [yarım] Personel referans taslakları + F13.5 soru koşusu
- **Yapılan:** 34 personel sorusunun taslak cevabı; her birinde belge, madde, sayfa, birebir alıntı, "mutlaka olmalı" ve "olmamalı" maddeleri. `eval/runners/referans.py`: `check` alıntıyı söylenen sayfada arar, `review` onay tablosunu üretir. Taslaklar yalnız belgelerden yazıldı, modelin cevaplarına bakılmadı.
- **Koşu `mevzuat_temel`** (8B, bugünkü varsayılanlar): 116 senaryo / 128 mesaj, 0 hata. Medyan 6,4 sn/mesaj, en uzun 94,6 sn, ilk token medyanı 1,33 sn. Son mesajda "dokümanda yok" diyen senaryo: P 12/34, Ö 18/58, R 8/10, MT 2/4, A 9/10. **128 cevabın hiçbirinde [n] atfı yok.** Henüz puanlanmadı.
- **Bulgular:**
  - Personel sorularının 30'una belgelerde tam, 3'üne kısmi cevap var (P08, P14, P26); P34'ün cevabı belgelerde yok. Taslaklara göre 12 "yok" cevabından yalnız biri (P34) tam haklı, ikisi (P14, P26) kısmi; 9'unda cevap belgelerde duruyor.
  - Eski ve yeni ölçüt belgeleri (2017, 2023) sitede yan yana duruyor; 2017'dekiler kaldırılmış. Arama eskisini getirirse cevap yanlış olur (ör. P02: 400 yerine 240).
- **Karar:** Cevap anahtarı git dışı (`.gitignore`), depo herkese açık.
- **Doğrulama:** `referans check` → 34 taslak, 82 alıntı, 0 sorun. 2 yeni birim testi; `scripts\check.ps1` yeşil.
- **Kalan:** Kullanıcı onayı (`eval/results/mevzuat/referans_kontrol_personel.xlsx`), öğrenci ve R/MT/A taslakları.
- **Commit:** `F13.4 [yarım]: referans denetimi ve personel taslakları`

### 2026-12-16 · F13.3 Senaryo koşu betiği
- **Yapılan:** `eval/runners/senaryo.py`. `run`: 53 belgeyi geçici kütüphaneye yükler, 116 senaryoyu (128 mesaj) gerçek `ChatService` ile 8B'ye sorar (sıcaklık 0, seed 42, kapsam bütün belgeler); çok turlular aynı sohbette. Her senaryo bitince `runs/<etiket>.jsonl`'e yazılır, aynı komut kaldığı yerden sürer; ayarlar farklıysa durur. `--set ad=değer` F13.6 deneyleri için. `excel`: hocanın tablosunun kopyasını doldurur; "Token" = istem + cevap. `temporary_library`'ye `directory` parametresi eklendi.
- **Karar:** GitHub deposu herkese açık; hocanın soru dosyası, doldurulmuş kopyalar ve cevap kayıtları git dışında.
- **Doğrulama:** 7 senaryoluk deneme iki parçada koştu (3 + 4), ikinci koşu ilk üçünü yeniden sormadı; 0 hata. Excel kopyası doldu, sonuç listesi (açılır menü) korundu, asıl dosya değişmedi. Kütüphane 2489 parça, kurulum ~60 sn; mesaj başına ~5 sn → tam koşu tahmini ~11 dk. 6 yeni test; `scripts\check.ps1` 8/8 OK.
- **Denemeden ilk izlenimler (ölçüm değil):**
  - P02 doğru: 240 puan, 2023 ölçütleri s. 16 Tablo 8'den (sayfa görüntüsüyle karşılaştırıldı).
  - Ö07 yanlış "yok": mezuniyet için GNO ≥ 2,00 hükmü belgede var (Ön Lisans ve Lisans Yönetmeliği s. 11) ama ilk 4 parçaya girmedi → arama sorunu.
  - MT01'de bilgi veren ara mesajlara "Bu bilgi dokümanda yok" deniyor; beklenen davranış soru sorup bilgiyi korumak.
  - R09, A05, A09: uydurmadı.
  - 7 senaryonun hiçbirinde cevap metninde [n] atfı yok; Excel'de modele verilen parçalar yazılıyor.
- **Commit:** `F13.3: senaryo koşu betiği`

### 2026-12-16 · F13.1–F13.2 Faz 13 planı, mevzuatın indirilmesi ve okunabilirlik
- **Neden:** Danışman hoca 116 senaryoluk testi (`CU_RAG_Test_Senaryolari.xlsx`) verdi. Teslim 28 Aralık 2026. Kullanıcı kararı: yalnız 8B denenir, tez yazısı sonraki iş (K-41).
- **Tablonun durumu:** 116 sorunun hepsi yazılı; referans cevap, kaynak, madde ve sonuç sütunları boş. "Beklenen davranış" yalnız son 24 senaryoda (R, MT, A) dolu.
- **Yapılan:** `eval/runners/mevzuat.py` (`download`, `check`). PDF'ler `eval/datasets/mevzuat/` altında, git dışı; `manifest.csv` ve `okunabilirlik.csv` depoda.
- **Doğrulama:** `download` → 53 belge (16 personel, 37 öğrenci), 0 sorunlu. `check` → 401 sayfa, ~1,05 milyon karakter, 0 okunamayan, 0 OCR'lı sayfa. Türkçe harf oranı ve bozuk karakter taraması: bozulma yok. `scripts\check.ps1` → 8/8 OK.
- **Bulgular (F13.4–F13.6 için):**
  - Atama ölçütlerinin **iki sürümü** yayında: "Öğretim Üyeliğine Yükseltilme ve Atanma Ölçütleri" (Aralık 2017, değişiklikli) ve "Öğretim Üyesi Kadrolarına Atama ve Yükseltilme Ölçütler" (Aralık 2023, 24/12/2024 değişiklikli). Model eski sürümden cevap verebilir; P01–P10'da referansın hangi sürüme dayandığı ve geçiş hükmü yazılacak.
  - Puan ölçütleri tablolarda (Ek 1, Ek 2); parçalama tabloyu bölebilir (bkz. B11).
  - Bazı sorular üniversite mevzuatının dışına taşıyor olabilir (ör. doktor öğretim üyeliği ve disiplinde 2547 sayılı Kanun). Dizinde olmayan kaynak gerekiyorsa F13.4'te işaretlenecek.
- **Commit:** `F13.1–F13.2: ÇÜ mevzuatı indirme ve okunabilirlik`

### 2026-12-14 · F12.8 Faz 12 kapanışı (`v2-faz12`, `v2.3.0`)
- **Belgeler:** `docs/walkthrough/faz12.md` (kaynak paneli ve zustand deposu, context ile atıf parlaması, kapsam tek yerde, boş sohbet aşamaları, küçük resim, bölünmüş görünüm, ölçüm panosu, komut paletinin Türkçe katlaması, radyo grubu klavyesi). Demo senaryosu v2.3: yükleme bırakmayla ve çiplerle, kaynak paneli ve kartlar, doküman kartları, Laboratuvar'ın üç sekmesi, `Ctrl+K`; "v2.3 için yeni maddeler" prova listesi (kullanıcı işaretler). README: kaynak paneli, çipler, palet, analizin yeni süresi ve önden analiz; test sayıları 369 Python + 68 arayüz.
- **Elle kabul kullanıcıda:** tarayıcıda görsel tur ve ekran okuyucu denetimi prova listesinde; ajan bunları ekran görmeden yapamadı.
- **Doğrulama:** `check.ps1` 8/8 (ruff, format, mypy, pytest 359, eslint, tsc, vitest 68, vite build; ilk JS gzip 271 / 300 KB).

### 2026-12-14 · F12.7 Cila: komut paleti, erişilebilirlik denetimi
- **Komut paleti** (`components/layout/CommandPalette.tsx`, `Ctrl+K`): yeni sohbet, Dokümanlar, Laboratuvar, kayıtlı sohbetler ve dokümanlar tek arama kutusundan. Arama Türkçe aksan ve ı/i farkını katlar ("izin" ile "İZİN" eşleşir). Yerel `<dialog>` (`showModal`: odak içeride kalır, kapanınca geri döner); giriş `combobox`, sonuçlar `listbox`/`option`, `aria-activedescendant`, ↑/↓/Enter/Esc. Kabuğa bağlandı.
- **Önceki commit'lerle gelen F12.7 parçaları:** tek `Banner` bileşeni (hata `role="alert"`, diğerleri `status`; her tonun simgesi var, renk tek başına anlam taşımıyor), segmentli cevap modu, kullanıcı mesajı balonu (F12.3–F12.4 commit'i); Laboratuvar'da cam `Select` (F12.6).
- **Erişilebilirlik denetimi (elle; projede otomatik araç yok, yeni bağımlılık eklenmedi):** segmentli cevap modunda ARIA radyo grubu deseni eksikti. Grupta tek sekme durağı (`tabIndex`) ve ←/→/↑/↓ ile seçim eklendi, testi yazıldı. Palet, kaynak paneli (Esc, ←/→, odak), bildirimler ve kapsam çipleri (× düğmeleri adlı) gözden geçirildi. Ekran okuyucu ile gerçek tur F12.8 provasında kullanıcıya.
- **Doğrulama:** `CommandPalette.test.tsx` (açma, aksan/ı katlama, Enter ile gezinme), Composer klavye testi. `check.ps1` 8/8 (vitest 68, ilk JS gzip 271 / 300 KB).

### 2026-12-14 · F12.6 Laboratuvar alt sekmeleri ve ölçüm panosu
- **Alt sekmeler:** Laboratuvar artık Arama denemesi · İstem · Ölçümler. Arama denemesinde yöntemler yan yana sütunlarda, her sonuç skor çubuklu; birden çok yöntemin bulduğu aynı parça aynı renkle işaretlenir (`sharedChunkColors`). Yöntem seçimi cam `Select` bileşeniyle.
- **Ölçümler panosu** (`MetricsPanel.tsx`): kalite kapıları Q1–Q12 ve hız hedefleri H1–H8 kart olarak (`gates.ts`; durum: geçti · sınırda · bilgi). H4 122 sn, H5 ~58 sn Faz 11 sonuçlarıyla güncel; H8 1,02 sn "sınırda". Deney kayıtlarından (`/lab/experiments`) Recall@1 ve Recall@4 SVG grafiği: deney başına yatay gruplu çubuklar, tek eksen (0–1), üstüne gelince değerler; renkler koyu yüzeyde doğrulayıcıdan geçti (#338ced, #0aac23), lejant var, tablo görünümü "Deney sonuçları".
- **Doğrulama:** `MetricsPanel.test.tsx` (deney noktaları, kapı kartları). Hazırlanan anlık görüntüde eslint, tsc, vitest 66, vite build; **ilk JS gzip 270 / 300 KB** (bütçe korundu), tüm JS 365 / 400 KB.

### 2026-12-14 · F12.5 Dokümanlar ızgarası ve bölünmüş ayrıntı
- **Küçük resim:** `GET /api/documents/{id}/thumbnail`, ilk sayfanın 320 px PNG'si (`FileStore.thumbnail()`, PyMuPDF; ilk istekte `<id>.thumb.png` olarak saklanır, `Cache-Control` bir gün). `api.gen.ts` uygulamanın şemasından yenilendi (yalnız bu uç nokta eklendi).
- **Izgara:** `DocumentCard.tsx`: küçük resim, tür ve sayfa sayısı, "Analiz hazır" ya da "Analiz hazırlanıyor…" rozeti (F11.5 `analysis_state`), "Sohbete başla" (dokümanı kapsama alıp sohbete geçer). Dokümanlar sayfası listeden kart ızgarasına geçti.
- **Bölünmüş ayrıntı:** geniş ekranda (`useMediaQuery`, ≥ 1100 px) solda önizleme, sağda Analiz · Metin · Parçalar sekmeleri; bir atfa tıklamak soldaki önizlemeyi o sayfaya götürür. Dar ekranda eski sekme düzeni.
- **Analiz paneli:** rapor başlıklarına göre bölüm kartlarına ayrılır (`splitSections`), "Raporu indir" (Markdown). Önden analiz sürerken "arka planda hazırlanıyor" bildirimi ve durum yenilemesi (F11.5'in arayüz kısmı).
- **Doğrulama:** `DocumentCard.test.tsx`, AnalysisPanel ve DocumentDetail testleri, backend `test_ilk_sayfa_kucuk_resmi` ve 404 listesi. Hazırlanan anlık görüntüde eslint, tsc, vitest 64, vite build (ilk JS gzip 270 / 300 KB), pytest 359, ruff, mypy. **Duman turu (HTTP):** uygulama geçici veriyle 8767 portunda açıldı. Word yüklendi; küçük resim 200, `image/png`, 39 KB; görüntü elle bakıldı (sayfa doğru çiziliyor). Bilinmeyen doküman 404, `/documents` ve `/documents/<id>` arayüzü 200. Süreç PID ile kapatıldı. Tarayıcıda görsel tur kullanıcıya bırakıldı (F12.8 Demo provası).

### 2026-12-14 · F12.3–F12.4 Kapsam tek yerde; boş sohbet, öneri kartları, her yere bırakma, adım adım durum
- **Tek commit, iki adım:** `Composer.tsx` ve `ChatPage.tsx` iki adımın (kapsam çipleri, bırakma, boş sohbet) değişikliklerini birlikte taşıyor. Aynı dosyalardaki F12.7 parçaları da burada: tek uyarı bileşeni `components/ui/Banner.tsx` (ChatPage'deki bütün durum ve hata satırları), cevap modunun segmentli kontrolü (`role="radiogroup"`), kullanıcı mesajı balonu (CSS "Cila" bölümü).
- **F12.3 kapsam tek yerde:** kenar menüsündeki kütüphane artık bir gezinme listesi: onay kutusu yok, satır dokümanın ayrıntısını açar, menüde "Bu dokümanla sohbet et". Kapsam yalnız yazı kutusunun üstündeki çiplerle seçilir: her seçili doküman bir çip (× ile çıkar), hiçbiri seçili değilse "Genel sohbet: bütün kütüphane", "Doküman seç/ekle" açılır listesi. `Sidebar` kapsam mantığını bıraktı.
- **F12.4 boş sohbet:** `EmptyChat.tsx`: dosya bırakma alanı, son dokümanlardan hızlı seçim, kapsam seçiliyken şablon öneri kartları (tıklayınca soru sorulur). Dosya pencerenin herhangi bir yerine bırakılabilir (`drop-overlay`). `useChatStream` artık adımı da bildirir (`stage`: aranıyor → N parça bulundu → yazıyor) ve `StreamSteps` bunu gösterir.
- **Doğrulama:** `Library.test.tsx`, `EmptyChat.test.tsx`, Composer testleri (çipler, segmentli mod). Hazırlanan anlık görüntüde eslint, tsc, vitest 59, vite build; ilk JS gzip 270 / 300 KB.

### 2026-12-14 · F12.1–F12.2 Uygulama içi kaynak paneli; kaynak kartları, kanıt şeridi, atıf parlaması
- **Tek commit, iki adım:** `SourcesPanel.tsx` ve `MessageView.tsx` iki adımın değişikliklerini birlikte taşıyor (panel açma ve kartlar aynı bileşende); ayrı commit ara durumda derlenmeyen bir dosya bırakırdı.
- **F12.1 kaynak paneli:** `features/sources/viewerStore.ts` (zustand: açık kaynaklar, seçili sıra, `viewerLinkHandler`) ve `SourceViewer.tsx`. Bir `[n]` atfına ya da kaynak kartına tıklayınca sağda bir panel açılır: üstte alıntılanan parça, altta PDF'in o sayfası (`iframe`, `blob:…#page=N`). Kaynaklar arasında ←/→ ile ya da düğmelerle geçilir, Esc kapatır, "Yeni sekmede aç" eski davranışı korur. Kabuk `data-viewer` ile genişliği paylaştırır. Karar K-39: pdf.js eklenmedi (tarayıcının görüntüleyicisi yeterli, ilk JS bütçesi).
- **F12.2 kartlar ve şerit:** cevabın altında kanıt şeridi (model · N kaynak · ilk token · toplam süre) ve varsayılan açık kaynak kartları (doküman türü simgesi, sayfa, alıntı, skor çubuğu); ham ayrıntı "Arama ayrıntısı"nda. Atıf ile kart birbirini vurgular (`GlowContext`); Markdown bileşenleri `useMemo` ile sabitlendi, vurgulama sırasında odak kaybolmuyor.
- **Doğrulama:** `SourceViewer.test.tsx` (açma, geçiş, Esc, bağlantı yakalayıcı), `MessageView.test.tsx` (kartlar, şerit, parlama). Hazırlanan anlık görüntüde eslint, tsc, vitest 53, vite build; ilk JS gzip 270 / 300 KB.

### 2026-12-14 · F11.8 Faz 11 kapanışı (`v2-faz11`, `v2.2.0`)
- **Belgeler:** `docs/walkthrough/faz11.md` (ölçüm, ısınma, tekrar eden parça, paralel OCR, analiz hızı, önden analiz, çok biçimli set, kapı); `docs/RESULTS.md` "Faz 11 (v2.2)" tablosu ve sınırlılıklar; README özet tablosu; Demo senaryosu v2.2 (açılışta ısınma, analizin kendiliğinden hazır olması, yeni sayılar).
- **Bayat regresyon testi:** `test_v1_parity` (yalnız `pytest -m ollama` ile koşar) R@1 0,72 bekliyordu; Ollama güncellemesinden beri v1'in kendisi de 0,70 veriyor (F8 bulgusu, R14). Beklenen değerler güncel ölçüme göre düzeltildi; `pytest -m ollama` 8/8.
- **Hız hedefleri:** H1 3,9 sn ✔ · H2 2,31 sn ✔ · H3 1,86 sn ✔ · H4 122 sn ✔ · H5 kendiliğinden ✔ · H6 0,69 sn ✔ · H7 sıcak ilk token 0,46–0,50 sn ✔ · H8 1,02 sn (≤ 1 sn sınırında, GPU güç durumu). Doğruluk deneyleri kapıyı geçmedi, varsayılanlar değişmedi (K-40).
- **Laboratuvar ölçüm panosu** (`gates.ts` H4/H5 değerleri) Faz 12 arayüz dosyalarıyla F12.6'da gelir.
- **Doğrulama:** `check.ps1` 8/8 (ruff, format, mypy, pytest 358, eslint, tsc, vitest, vite build).

### 2026-12-14 · F11.7 Doğruluk deneyleri (kapılı): hiçbiri varsayılan olmadı (K-40)
- **(a) Komşu parça genişletme:** `rag/retrieval/neighbors.py` `NeighborRetriever`. Bulunan her parçaya aynı sayfadaki önceki ve sonraki parça eklenir; örtüşme bir kez yazılır, sonuçlarda zaten olan parça tekrarlanmaz, sıra ve skor değişmez. `VectorStore.get_chunks()`, ayar `ADA_CONTEXT_NEIGHBORS` (varsayılan 0). 3B 63'lük sette 90 → 92, çok biçimli sette 59 → 60. Ama ilk token 457 → 802 ms (H7 ✘), devam soruları 9 → 6, 2 cevap durmadı → varsayılan değil, seçenek olarak kaldı.
- **(b) structure 700/70:** arama R@1 0,70 → 0,79, R@4 0,95 (eşit), R@2 0,89 → 0,84. 3B 63'lük sette 90 → **86**, yanlış "yok" 4 → 8 (✘). Çok biçimli sette 62/62.
- **(c) Embedding adayları** (`ollama pull bge-m3`, `qwen3-embedding:0.6b`): `bge-m3` R@4 0,93 (✘, R@1 0,77). `qwen3` talimatsız R@4 0,91 (✘). `qwen3` + sorgu talimatı R@4 0,95, 3B 93/114, ama "yok" 5/6 (✘), yanlış "yok" 7/57, ilk token +137 ms. Yükleme süresi üç modelde aynı sınıfta (112 s. 4,4–5,0 sn).
- **(d) Yeniden sıralayıcı yapılmadı:** H7'ye kalan pay ~140 ms, Ollama'da yeniden sıralayıcı yok (PyTorch bağımlılığı ve VRAM paylaşımı gerekir). R@8 0,98: hataların çoğu üretimde.
- **Betikler:** `generation run` için `--context-neighbors`, `--chunker`, `--chunk-size`, `--overlap`, `--embedding-model`, `--query-prefix`; `retrieval` için `--embedding-model`. Ayrıntı `eval/results/F11_dogruluk.md`, karar PLAN K-40.
- **Doğrulama:** komşu parça birim testleri (örtüşme, sayfa sınırı, tekrar yok, fabrika), `get_chunks` depolama testi; hazırlanan anlık görüntüde pytest, ruff, mypy.

### 2026-12-14 · F11.6 Çok biçimli doğruluk seti ve temel ölçüm
- **Set:** `eval/runners/multiformat.py build` dört kurgusal doküman üretir: Word yönetmelik, 7 slaytlık PowerPoint, iki sayfalı Excel ve metin katmanı olmayan taranmış PDF. `test_seti_cok_bicim.csv` 35 soru: 31 cevaplı (basit 8, sayı 18, çoklu 5) ve 4 "yok". `multiformat check`: bütün kanıtlar uygulamanın okuduğu metinde birebir geçiyor (taranmış PDF'te OCR çıktısında).
- **Betikler:** `eval/common.py` `QA_SETS` ve `qa_set()`; `generation run` ve `retrieval` için `--set 63 | cok_bicim`.
- **Temel sonuç:** arama R@1 0,90 · R@4 1,00 · MRR 0,944. 3B **59/62**, "yok" 4/4, yanlış "yok" 0/31; 8B **62/62**, "yok" 3/4. Excel'in 18 sayı sorusu iki modelde de tam. 3B'nin hataları Word'de (babalık izni 5 gün dedi). 8B, taranmış genelgede olmayan bütçeyi başka dokümandan verdi (doküman karıştırma). `eval/results/F11_dogruluk.md`.
- **Not:** 8B koşusu ilk denemede Ollama'nın CUDA başlatma hatasıyla düştü (aynı anda embedding modeli indiriliyordu); yeniden koşuldu.
- **Doğrulama:** hazırlanan anlık görüntüde pytest, ruff, mypy.

### 2026-12-14 · F11.5 Önden analiz (arka plan kuyruğu)
- **`services/prefetch.py` (`AnalysisPrefetcher`):** yükleme bitince (`IngestionQueue.on_ready`) ≤ 30 sayfalık doküman analiz sırasına girer ve tek bir arka plan iş parçacığında yazılır. Açılışta raporu olmayan kısa dokümanlar yeniden sıraya girer. Ayarlar `ADA_ANALYSIS_PREFETCH`, `ADA_ANALYSIS_PREFETCH_MAX_PAGES`; testlerde kapalı.
- **Sohbet önce gelir:** soru ve kullanıcının başlattığı analiz `prefetch.interactive()` içinde çalışır. Süren önden analizin akışı iptal edilir, kullanıcı işi bitip 3 sn sessizlik olunca sürer. `AnalysisService` bölüm notlarını bellekte tutar (doküman, model, şablon, bölüm metni); kesilen analiz bitmiş bölümleri yeniden üretmez. Rapor başka bir sohbet modeliyle yazıldıysa o da gösterilir.
- **BİLGE etkinse çalışmaz.** Doküman silinince sıradan çıkar.
- **API:** `DocumentOut.analysis_state` (none · queued · running · ready); `api.gen.ts` yenilendi. Arayüzdeki gösterim ("Analiz hazır" ve "hazırlanıyor…" rozetleri, Analiz sekmesinin bildirimi) Dokümanlar ekranıyla aynı dosyalarda olduğu için F12.5 commit'iyle gelir.
- **Ölçüm (`speed --parts prefetch`, gerçek uygulama):** yüklemeden 4,1 sn sonra analiz kendiliğinden başladı, **57,7 sn** sonra hazır (H5 ✔). Analiz sürerken sorulan sorunun ilk token'ı **0,70 sn**, analizden sonra sıcak 0,73 sn (ölçüt ≤ H7 + 0,3 ✔). `eval/results/F11_hiz.md`.
- **Doğrulama:** `tests/integration/test_prefetch.py` (kısa doküman kendiliğinden analiz edilir, ayar kapalıyken çalışmaz, kullanıcı işi durdurur ve biten bölümler yeniden üretilmez, BİLGE etkinken bekler, silinen doküman sıradan çıkar), analiz servisi ve API testleri; hazırlanan anlık görüntüde pytest, ruff, mypy.

### 2026-12-14 · F11.4 Analiz hızı: bağlam 8192 ve kısa not şablonu
- **Bağlam (K-38):** Ollama `num_ctx` 4096 → **8192**. Analizde bölüm sayısı yarıya iner (112 s.: 40 → 17, 28 s.: 10 → 5). Sohbet kapısı geçti: 3B 90/114 (63 cevabın 63'ü 4096 ile aynı), 8B 98/114, "yok" ikisinde de 6/6. 8B'nin GPU payı değişmedi (3,6 GB); KV önbelleği RAM'de +0,58 GB.
- **Kısa not şablonu `doc_notes@v2`:** en çok 260 token, 3–6 madde, madde başına ≤ 20 kelime. Ayar `analysis_notes_template` (varsayılan v2). v1 notlarıyla 8192'de 112 sayfanın raporu yoğunlaştırma yüzünden 10 atıfa düşüyordu; v2 ile yoğunlaştırma gerekmiyor.
- **Ölçüm (`eval/runners/analysis_quality.py`, yeni):** geçici kütüphanede analiz, atıf geçerliliği/desteği, bölüm kapsamı, 8B hakem karşılaştırması. 112 sayfa 297,8 → **122,3 sn** (H4 ≤ 150 ✔), 28 sayfa 94 → 51 sn; atıfların %100'ü geçerli (16/16 → 34/34, 30/30 → 53/53), kapsam 0,225 → 0,425, hakem ESIT. Puanlayıcıdaki "(s. N)" cümle bölme hatası düzeltildi, eski koşular `--rescore` ile yeniden puanlandı.
- **Sapma:** bölümlerin eşzamanlı üretimi (`OLLAMA_NUM_PARALLEL` kullanıcının Ollama kurulumunu değiştirirdi, VRAM dar) ve notların arayüze akışı yapılmadı; H4 tek yuvayla geçti. Ayrıntı `eval/results/F11_hiz.md`.
- **Doğrulama:** hazırlanan anlık görüntüde pytest, ruff, mypy.

### 2026-12-14 · F11.3 Yükleme hattı: tekrar eden parça, paralel OCR, anlık iş durumu
- **Tekrar eden parça:** `_embed_and_store` aynı metinli parçaları bir kez gömer, vektörü bütün kopyalarına dağıtır (parçalar ve sayfa bilgileri aynen saklanır). 112 sayfalık test dosyası 16,2 → **3,9 sn** (H1). Not: o dosya İSG × 4; tekrarsız 112 sayfada embedding hâlâ ~14 sn (Ollama ~47 parça/sn, K-36). Embedding paket boyu ve eşzamanlılığı F11.1 taramasına göre değiştirilmedi: hızı etkilemiyor.
- **Paralel OCR:** `formats/ocr.py` paylaşılan bir süreç havuzu (çekirdek/2, en çok 4) kurar; 3+ taranmış sayfa havuzda, daha azı sırayla okunur. Havuz açılışta ısıtılır (`Services.warm_up`): soğuk havuz ~2,3 sn açılış maliyetiyle kazancı yiyordu (F11.1 denemesi). 4 sayfa tarama 4,2 → **1,86 sn** (H3), metin birebir aynı. İlerleme "OCR: sayfa X / Y".
- **Arayüz iş durumu (sapma, K-37):** SSE yerine `useJobs()`: sürmekte olan iş varken 400 ms aralıkla yoklar, iş yokken hiç sormaz (önce 1–3 sn sabit aralık). Yazı kutusu, kütüphane ve Dokümanlar sayfası aynı kancayı kullanır. Word → "Hazır" **2,31 sn** (H2).
- **Doğrulama:** `python -m eval.runners.speed --label f11_3_yukleme --parts ingest`; arama eşdeğerliği `f11_3_esdeger` R@k ve MRR `f10_pdf_yolu` ile aynı, `index_version` değişmedi. Yeni testler: paralel OCR metni aynı, aynı metinli parçalar bir kez gömülür, `useJobs` yoklama aralığı. `check.ps1` 8/8.

### 2026-12-14 · F11.2 Açılışta ısınma ve embedding modelini bellekte tutma
- **Isınma:** `Services.start()` arka planda (`warm-up` iş parçacığı) önce embedding modeline bir sorgu gömdürür, sonra varsayılan sohbet modelini tek token ürettirerek belleğe yükler (`ModelManager.warm_up`; VRAM politikasına uyar, BİLGE ısıtılmaz). Isınma sürerken `/models` o modeli "loading / Isınıyor…" gösterir. Ollama kapalıysa sessizce vazgeçer. Ayar `ADA_WARMUP_ON_START` (testlerde kapalı).
- **Bellekte tutma:** embedding isteğine `keep_alive` (`ADA_EMBED_KEEP_ALIVE`, varsayılan `30m`, sohbet modelleriyle aynı) eklendi. Ollama'nın 5 dakikalık varsayılanı dolunca bir sonraki soru ~1,9 sn bekliyordu.
- **Doğrulama:** `python -m eval.runners.speed --label f11_2_isinma --parts app --idle-minutes 6` (gerçek uygulama, geçici veri, port 8765): sunucu 2,5 sn'de hazır, açılıştan 20 sn sonra ilk soru **ilk token 0,69 sn** (H6 hedef ≤ 2 sn, temel 6,6–9,1 sn); 6 dk boşta kaldıktan sonra ilk token **1,02 sn** (H8 hedef ≤ 1 sn, sınırda; temel 1,9 sn; kalan fark ekran kartının boşta güç durumu). Ollama `/api/ps`: embeddinggemma'nın bellekten düşme zamanı son istekten 30 dk sonra. Sıcak ilk token (H7) değişmedi: ısınma yalnız açılışta çalışıyor.
- Yeni testler: açılışta ısınma (`test_app`), keep_alive iletimi (2), ısınırken durum, BİLGE ısıtılmaz, ısınma hatası uygulamayı durdurmaz. `check.ps1` 8/8.
- Not: `num_ctx` 8192 sohbet kapısı (F11.4 için) bu sırada koşuldu: 3B 90/114 (63 cevabın 63'ü 4096 ile aynı), 8B 98/114, "yok" ikisinde de 6/6 → `eval/results/F11_hiz.md`.

### 2026-12-14 · F11.1 Faz 11–12 planı ve hız ölçümünün temeli
- **Plan:** kullanıcı yavaşlıktan (yükleme, analiz, cevap) şikâyetçi ve doğruluk artışı istiyor. PLAN'a Faz 11 "Hız ve doğruluk" (hedef tablosu H1–H8, D1–D4) ve Faz 12 "Arayüz ve jüri vitrini" (önceki arayüz tavsiyeleri) yazıldı. Önce Faz 11 (K-35). Kullanıcı gece boyunca iki fazın da sırayla bitirilmesini istedi.
- **Ölçüm betiği:** `eval/runners/speed.py` (yükleme aşama aşama, embedding paket × eşzamanlılık taraması, sohbet soğuk/boşta/sıcak, analiz bölüm süreleri). Sonuçlar ve yorum: `eval/results/F11_hiz.md`, ham JSON `eval/results/speed/`.
- **Temel sayılar:** 112 sayfa yükleme 16,2 sn (embedding 13,4 sn, okuma 0,16 sn); soğuk embedding yükü 4,6 sn; ilk soru (soğuk) ilk token 9,1 sn; embedding düşmüşken 1,9 sn; sıcak 0,45 sn; analiz 28 sayfa 94 sn, 112 sayfa 298 sn (40 bölüm × 6,2 sn); 4 sayfa tarama OCR 3,6 sn.
- **Embedding teşhisi:** Ollama paketleri tek tek işliyor; paket boyu ve eşzamanlılık hızı değiştirmiyor (~47 parça/sn, vektörler birebir aynı). Aynı model llama.cpp `--embedding` ile 5 kat hızlı (2,9 sn / 672 parça), ama Ollama'nın dosyasında modelin son iki katmanı yok; tam modelin vektörleri farklı. Arama kapısı: dense R@4 0,93 ✘; hibritle R@4 0,95 ama 3B üretim 87/114 ve "yok" 4/6 ✘. **K-36:** embedding Ollama'da kalır, llama.cpp yolu kodda seçenek (`ADA_EMBEDDING_BACKEND`, `rag/embedding/llamacpp.py`, testli). Model dosyası `C:\AI\embeddinggemma` (unsloth BF16, SHA-256 `95a1f284…`).
- **Analiz teşhisi:** paralel istek %12 (değmez); `num_ctx` 8192 bölümleri yarıya indiriyor (VRAM +420 MB) → F11.4'te sohbet kapısıyla denenecek.
- Ölçüm araçlarına `--embedding-backend/--embedding-url` (arama ve üretim) ve `--num-ctx` (üretim) eklendi. `report` komutu `generation_summary.csv`'yi yalnız verilen etiketlerle yeniden yazıyor; dosya her seferinde geri alındı, sonuçlar `runs/` ve bu belgede.
- **Doğrulama:** ölçümler yukarıda; yeni birim testleri `test_embedding_llamacpp.py` 5/5.

### 2026-12-13 · F10.7 ek: kod kutusu gibi görünen cevap ve yazı kutusundan yüklenen dosyanın seçilmesi (kullanıcı isteği)
- **Hata:** Word dokümanına sorulan özet sorusunda 8B raporu bütünüyle bir ```` ```markdown ```` çitine sardı; arayüz cevabı tek renkli, kaydırmalı bir kod kutusu olarak çizdi. Word okuyucu modele Markdown vermiyor; biçimden bağımsız, modelin ara sıra yaptığı bir şey. Kullanıcının sohbeti silinmişti, ham cevap görülemedi; görüntü bu çitle birebir uyuşuyor.
- **Düzeltme (yalnız görüntü, istem/RAG değişmedi → kapı gerekmez):** `lib/answerText.ts` `unwrapAnswer`: `markdown`/`md` dilli çiti (akışta kapanışı gelmemişken de), cevabın ilk satırındaki içi Markdown olan dilsiz çiti ve bütün satırlardaki ortak girintiyi kaldırır; cevabın içindeki gerçek kod blokları kalır. Sohbet mesajı (`MessageView`) ve doküman Analiz sekmesi (`AnalysisPanel`) çizmeden önce bunu kullanır.
- **Otomatik seçim:** yazı kutusundaki "Dosya ekle" (ya da yazı kutusuna sürükle-bırak) ile yüklenen dosya, işlenmesi bitince o sohbetin kapsamına eklenir; aynı dosya zaten varsa (DOCUMENT_EXISTS) var olan doküman seçilir. Kenar kütüphanesinden yüklenen dosya seçilmez. `features/chat/autoScope.ts` (zustand) iş kimliği + hedef sohbet ("draft" ya da sohbet kimliği) tutar; iş bitmeden soru gönderilip sohbet oluşursa hedef yeni sohbete taşınır.
- **Doğrulama:** `check.ps1` 8/8, vitest 46 (yeni: `answerText` 7, Composer otomatik seçim 2, MessageView çitli cevap 1). Kendi sunucum (8765, geçici veri) + headless Chrome (CDP `DOM.setFileInputFiles`): yazı kutusundan `deneme.pdf` → kenar çubuğunda seçili, yazı kutusunda "1 doküman içinde"; kenardan `kenar.txt` → seçili değil. Sunucu PID ile kapatıldı, geçici veri silindi.

### 2026-12-13 · F10.7 ek: karşılama, uyarı yeri ve kenardan doküman silme (kullanıcı isteği)
- Yapay zekâ uyarısı başlığın altından **yazı kutusunun hemen üstüne** taşındı: ikisi birlikte `composer-dock` içinde ekranın altına yapışık (sohbet uzasa da görünür), uyarı arkası buzlu küçük bir cam şerit. "En sona git" düğmesi yeni yüksekliğe göre kaydırıldı.
- Karşılamadan "Akıllı Doküman Analizi" çipi (sol üstte zaten var) ve alttaki açıklama paragrafı kaldırıldı. Başlık iki satırlı büyük bir başlık oldu: "Dokümanların hakkında" / marka yeşillerinden beyaza çok yavaş kayan ışıklı "ne öğrenmek istersin?". Üstünde CSS cam küre içinde analiz işareti (yavaş süzülme, nefes alan yeşil hale; hareket azaltmada durağan; WebGL değil).
- Kenar kütüphanesinde her dokümanın yanında ⋯ menüsü (sohbet satırındakiyle aynı bileşen): **Ayrıntıları aç**, **Dokümanı sil** (onay penceresiyle). Satır, onay kutusu + ad (`.doc-pick` etiketi) ve menü olarak ayrıldı; menüye tıklamak kapsamı değiştirmez. Silme kenar çubuğu ve Dokümanlar sayfasında ortak `useDeleteDocument` kancasıyla yapılır: taslak sohbetin kapsamından da çıkar, ayrıntı sayfası açıksa listeye dönülür.
- **Hata düzeltmesi:** silinen dokümanın "Hazır" yükleme kartı Dokümanlar sayfasında kalıyordu. Sunucu artık doküman silinince ona ait bitmiş işleri de siler (`JobRepository.delete_finished_for_document`, süren işe dokunmaz); sayfa bitmiş iş kartını hiç göstermez (doküman zaten listede). Başarısız işler "Tekrar dene" için kalır.
- **Doğrulama:** `check.ps1` 8/8 (pytest 336, yeni `test_dokuman_silinince_yukleme_kayitlari_da_gider`). Kendi sunucum (8765, geçici veri) + headless Chrome: karşılama ve Dokümanlar ekran görüntüleri; CDP ile ⋯ → Dokümanı sil → Sil tıklandı, sonra `/api/documents` 0, `/api/jobs` 0. Sunucu PID ile kapatıldı, geçici veri silindi.

### 2026-12-13 · F10.7 ek: sohbet karşılaması (kullanıcı isteği)
- Boş sohbetteki örnek soru düğmeleri ("Embedding nedir?", "İşverenin yükümlülükleri neler?") ve yazı kutusundaki "Enter gönder · Shift+Enter yeni satır" ipucu kaldırıldı (`prefill` mekanizması da kullanılmadığı için silindi).
- Laboratuvar arama kutusundaki "Ör. İşverenin yükümlülükleri neler?" örnek yazısı da kaldırıldı.
- Model seçim kutusunda yalnız modelin kısa adı görünür ("Ministral 3B · hızlı · Hazır" → "Ministral 3B"): açıklama ve durum ipucunda (title), durum renkli noktada (`role="img"`, ekran okuyucu için `aria-label`). Seçim kutusu seçeneğin bütün metnini gösterdiği için durum etiketi metinden tamamen çıkarıldı.
- Karşılama çipi "Yerel modellerle, kaynaklı cevap" → **Akıllı Doküman Analizi**; yanında yeni cam marka işareti `components/ui/AnalysisMark.tsx` (yarı saydam belge, büyüteç, yavaş parıltı; hareket azaltmada durağan; 20 px, çip yüksekliği değişmez).
- Sohbet başlığının altına her zaman görünen not: "Bu bir yapay zekâdır, hata yapabilir. Önemli bilgileri kaynaklarından kontrol et." (`role="note"`).
- **Doğrulama:** `check.ps1` 8/8; işaret PyMuPDF ile resme çevrilip görsel olarak kontrol edildi.

### 2026-12-13 · F10.8 Faz 10 kapanışı
- `docs/walkthrough/faz10.md` (sade anlatım), README (biçimler, yorumlu mod, analiz, OCR/LibreOffice sorun giderme, sınırlılıklar), ARCHITECTURE (biçim okuyucular, analiz servisi, yeni uçlar), RESULTS (Faz 10 tablosu), Demo_Senaryosu (7b: her biçim ve analiz; hazırlıkta OCR kontrolü ve analizin önceden oluşturulması).
- **Doğrulama:** `check.ps1` 8/8. Etiketler `v2-faz10`, `v2.1.0`; origin'e yüklendi.
- **Açık kalan:** LibreOffice bu makinede kurulu değil (eski .doc/.ppt/.xls için isteğe bağlı). `test_v1_parity` (ollama işaretli) R@1 0,70: F8'den beri bilinen Ollama farkı (K-24).

### 2026-12-13 · F10.7 Arayüz
- `api.gen.ts` yeniden üretildi (openapi-typescript, Türkçe karakterli yol okunamadığı için şema ASCII bir yoldan verildi).
- `lib/formats.ts`: dosya seçme süzgeci (sunucunun 26 uzantısıyla aynı), biçim etiketi ve simgesi, "N sayfa / N slayt · M sayfa OCR". Dokümanlar sayfası, kenar kütüphane ve yazı kutusu bütün biçimleri kabul eder; metinler "PDF" yerine "doküman/dosya". OCR kurulu değilse Dokümanlar sayfası `setup-ocr.ps1`'i gösteren uyarı verir (`GET /documents/formats`).
- Doküman ayrıntısı: **Analiz** sekmesi (`AnalysisPanel`: akışla ilerleme çubuğu ve rapor, Durdur, Yeniden oluştur, (s. N) → önizlemede o sayfa; kalın/italik içinde de), PDF dışı biçimde "önizleme üretilmiş PDF'tir" notu + **Orijinali indir**, okuma notları (OCR, satır sınırı…), slaytta "Slayt" birimi.
- Sohbet: yazı kutusunda **Kaynağa sadık / Yorumlu** düğmesi (tercih saklanır, genel sohbette kapalı, yorumlu modda 8B önerisi); istek `mode` gönderir. Doküman analizi cevabında (s. N) atıfları dokümanın sayfasına bağlanır, kaynak paneli "Analiz edilen dokümanlar" gösterir.
- **Doğrulama:** vitest 36/36 (yeni: AnalysisPanel 3, MessageView sayfa atfı, Composer mod düğmesi), eslint, tsc, build (ilk JS 268 KB gzip / 300). Tarayıcı aracı bu oturumda yoktu; yerine kendi sunucum (8765, geçici veri, gerçek 3B ve OCR) üzerinde uçtan uca HTTP denemesi: docx ve pptx yüklendi (2 sayfa / 2 slayt), orijinal indirildi, docx analizi 11,6 sn, ikinci istek önbellekten, "Bu belgeyi özetler misin?" → `doc_report@v1`, yorumlu modda atıflı cevap + Değerlendirme, olmayan bilgiye iki modda da "yok". Derlenmiş arayüzde yeni ekranların metinleri var. Sunucu PID ile kapatıldı, geçici veri silindi.

### 2026-12-13 · F10.5–F10.6 Yorumlu cevap modu ve doküman analizi
- **Sapma:** iki adım tek commit'te. Sohbet servisindeki mod alanı (F10.5) ile özet yönlendirmesi (F10.6) aynı dosyada ve birbirine bağlı; ayrı commit'te ilki ikincisiz derlenmezdi.
- **F10.5 ölçümü** (`eval/results/F10_kapi.md`): v1 3B "yok" 4/6. 3B istemdeki "önce bak / 1. / 2." adımlarını cevaba yazdı ("Kaynaklar soruyu cevaplıyor…"), iki hata da bundan. v2'nin `<…>` yer tutucusu aynen kopyalandı, ölçüm durduruldu. v3 (ölçülmüş v2d'nin düz anlatımı + Değerlendirme cümlesi) iskelet sorununu bitirdi. v4 her cümleye atıf ve "konu anılsa da ayrıntı yoksa yok de" kuralı: 3B "yok" 5/6, atıflı 54/54, atıf %98,8; **8B "yok" 6/6, atıf %100**. 3B'nin tek hatası soru 60 (Chroma'nın dili); v2d de geçemiyor. **K-34:** `rag_analysis@v4` analiz şablonu, kapı 8B'de geçti, 3B'de 5/6 kabul; arayüz yorumlu modda 8B'yi önerir. Varsayılan `strict` (`rag_chat@v1`) değişmedi.
- **F10.6:** `services/analysis.py` map-reduce (bölüm notları `doc_notes@v1` → gerekirse yoğunlaştırma → rapor `doc_report@v1`: Özet / Ana konular / Önemli bilgiler / Değerlendirme, (s. N) atıflı). `document_analyses` tablosu önbellek; doküman silinince yabancı anahtarla (CASCADE) silinir. Uçlar: `GET /documents/{id}/analysis`, `POST …/analysis` (SSE: status… → token… → done | error; `force` yeniden üretir). Sohbette `is_summary_request` (≤3 doküman, sohbet ailesi modeller) analiz yoluna gider; mesaj `doc_report@v1` sürümüyle, sorgu kaydı `route: document_analysis` ile saklanır.
- **Ölçüm:** 112 sayfalık PDF, gerçek 3B: 40 bölüm, 291 sn, rapor tam (ilk denemede 1100 token sınırında "Değerlendirme" kesildi → sınır 1600, "Önemli bilgiler" en çok 10 madde; sınıra takılan rapora artık görünür not eklenir, `metrics.truncated`). İkinci istek önbellekten 4 ms. Niyet kuralı 63 + 10 + 18 değerlendirme sorusunun hiçbirini yakalamıyor (`test_intent.py`).
- **Doğrulama:** `check.ps1` 8/8; pytest 335 geçti (yeni: `test_analysis_service.py` 13, `test_analysis_api.py` 4, `test_intent.py` 20, sohbet analiz modu 2). `test_v1_parity` (ollama işaretli, check dışı) R@1 0,70 ≠ 0,72: F8'den beri bilinen Ollama 0.40.22 farkı (K-24), arama kodu değişmedi.

### 2026-12-13 · F10.4 Kalite kapısı: metinli PDF yolu değişmedi
- **Arama (Q1, Q2):** `eval.runners.retrieval --label f10_pdf_yolu`, Ollama 0.40.22 (F8 ile aynı ortam, K-24). Kütüphane artık `formats.convert` üzerinden kuruluyor. `index_version` `76426b043e74` (aynı), 186 parça (aynı), R@1/2/4/6/8 = 0,70/0,89/0,95/0,96/0,98, MRR 0,818; **57/57 sorunun kanıt sırası F8 ile birebir aynı**.
- **Q9:** 112 sayfalık PDF, gerçek embedder ve OCR açıkken 13,5 sn (F8: 15,4 sn, kapı ≤ 25). Okuma ve "taranmış mı" denetimi 0,16 sn.
- Üretim ve istem değişmediği için Q3–Q8 yeniden koşulmadı (aynı parçalar, aynı istem). Uç durumlar F10.2–F10.3 testlerinde: bozuk/parolalı Office, boş dosya, ikili ".txt", yanlış uzantı (.docx içinde eski .doc), `;` ve Windows-1254 CSV, UTF-16, karışık PDF, 20.000 satır sınırı, OCR kapalıyken görüntü/tarama.
- Belge: `eval/results/F10_kapi.md`.

### 2026-12-13 · F10.3 Depolama, şema göçü, servis ve API
- **OCR modeli değişti (K-31 güncellendi):** gerçek 4 sayfalık taramada (`eval/datasets/edge_cases/taranmis.pdf`, ~100 dpi, 300 dpi'de okundu) `best` 11,0 sn / 946 kelime, `fast` 3,4 sn / 944 kelime (%99,2 aynı metin), 200 dpi'de ikisi de biraz daha kötü. **`tessdata_fast` seçildi**: 3,2 kat hızlı ve kayıp pratikte yok. 112 sayfalık bir tarama ~5 dk yerine ~1,5 dk sürer. `setup-ocr.ps1` fast 4.1.0'a ve yeni SHA-256'lara geçti, kurulum yeniden çalıştırılıp doğrulandı.
- **Dosya deposu:** `<id>.pdf` (önizleme; PDF'te dosyanın kendisi), `<id>.original.<uzantı>` (PDF değilse), `<id>.pages.json` (sayfa metinleri; OCR bir kez yapılıyor, "Metin" sekmesi ve reindex bunu okuyor). F10 öncesi dokümanda `.pages.json` yok; metin eskisi gibi PDF'ten okunuyor. Silme `<id>.*` dosyalarının hepsini götürüyor.
- **Şema 2:** `documents` tablosuna `kind`, `extension`, `ocr_pages`, `notes` eklendi. `create_all` var olan tabloya sütun eklemediği için `init_db`'ye `_add_missing_columns` yazıldı: eksik sütunu varsayılanıyla ekliyor, hiçbir şeyi silmiyor. Test: v2.0 şemasında elle kurulan veritabanı iki kez açıldı; eski satır `pdf/.pdf/0/[]` değerleriyle okundu.
- **Servis:** `ingest` artık `formats.convert` kullanıyor. İlerleme çubuğunun ilk %30'u okuma/OCR'a (yalnız okuyucu ilerleme bildirirse), gerisi embedding'e ayrıldı. Mesajlar "OCR: sayfa 3 (3 / 4)", "slayt 2 / 5" biçiminde. Metinli PDF'in parçaları ve sayfa metni v2.0 ile birebir aynı (test: `load_pdf` eşitliği, önizleme = dosyanın kendisi, orijinal ayrıca saklanmıyor).
- **API:** yükleme uzantıyı `is_supported` ile denetliyor; `DocumentOut`'a `kind`, `extension`, `unit` (slayt/sayfa), `ocr_pages`, `notes` eklendi. Yeni uçlar: `GET /api/documents/formats` (uzantılar, OCR ve LibreOffice kurulu mu) ve `GET /api/documents/{id}/original` (indirme). `PDF_NO_TEXT` mesajı güncellendi: artık "metni seçilebilen PDF yükle" demiyor, çünkü taranmış PDF okunabiliyor.
- **Testler:** OCR testlerde varsayılan olarak kapalı (`ADA_TESSDATA_DIR` geçici, var olmayan klasör), böylece sonuç makineye bağlı değil; OCR testleri açıkça açıyor. Taranmış uç durum testinin beklentisi `PDF_NO_TEXT` → `OCR_UNAVAILABLE` oldu (OCR kapalıyken). Çoklu yükleme testindeki "desteklenmeyen dosya" örneği `.txt`'ten `.zip`'e geçti. Örnek belge üreticileri `tests/doc_samples.py`'ye taşındı. Yeni: `tests/integration/test_multiformat.py` (9), `tests/api/test_formats_api.py` (4). Gerçek taranmış PDF, OCR açıkken 4 sayfa OCR'la yükleniyor.
- **Not:** VS Code'un Python eklentisinin oluşturduğu `.vscode/settings.json` F10.2 commit'ine yanlışlıkla girmişti. Bu commit'te git takibinden çıkarıldı; dosya diskte duruyor.
- Doğrulama: `check.ps1` **8/8**.

### 2026-12-13 · F10.2 Biçim okuyucuları, önizleme PDF'i, OCR
- **Yeni paket `backend/app/rag/ingestion/formats/`:** `convert(veri, dosya_adı)` → önizleme PDF'i + sayfa metinleri + notlar. Biçim uzantıdan anlaşılıyor ve içeriğin ilk baytlarıyla doğrulanıyor. Uzantısı `.docx` olan eski Word dosyası eski biçim yoluna gidiyor; OLE içinde "EncryptedPackage" geçen dosya parolalı sayılıyor; uzantısız `%PDF-` dosyası PDF olarak okunuyor.
- **Okuyucular:** `pdf` (metinli sayfa `load_pdf` ile birebir aynı; yalnız taranmış ya da kodlaması bozuk sayfa OCR'lanıyor), `image` (EXIF yönü, çok sayfalı TIFF, WebP, çözünürlük ayarı), `word` (başlık, madde, tablo, birleştirilmiş hücre, metin kutusu, sayfa sonu, resim OCR'ı), `slides` (slayt başına sayfa, okuma sırası, grup, tablo, grafik verisi, resim OCR'ı, konuşmacı notu, gizli slayt), `sheets` (XLSX/CSV, başlıklı satırlar, tarih/yüzde/mantıksal değer, 40 satırlık sayfalar, 20.000 satır sınırı, `;` ve Windows-1254), `text` (TXT, Markdown, HTML; UTF-8/BOM/UTF-16/Windows-1254 tespiti, ikili dosyayı reddetme), `legacy` (LibreOffice ile .doc/.ppt/.xls/.rtf/.odt/.odp/.ods; ayrı geçici profil, 180 sn sınır).
- **Önizleme (`render.py`):** Story ile HTML → A4 dizgisi. Her blok ve her tablo satırı kimlik alıyor; `element_positions` her birinin düştüğü sayfayı bildiriyor. Sayfa metni = o sayfaya düşen blokların arama metni. Test, 150 satırlık bir tablonun her satırının önizlemede aynı sayfada göründüğünü doğruluyor. Slayt ve tablo sayfaları `insert_htmlbox` ile tek sayfaya sığdırılıyor (gerekirse küçültülerek).
- **OCR yön düzeltmesi:** yan ya da ters taranmış sayfada Tesseract anlamsız harf yığını okuyordu. Okunan metin doğal kelimelere benzemiyorsa (büyük/küçük harf düzeni ve ünlü harf ölçütü) görüntü 90/180/270° döndürülüp yeniden okunuyor ve en çok kelime çıkaran yön seçiliyor. Düz sayfada ek maliyet yok. **İki hata bulundu ve düzeltildi:** (1) sayfayı `set_rotation` ile döndürmek OCR metnini kırpıyordu; döndürme artık piksel haritasına uygulanıyor. (2) Oran ölçütü 2 kelimelik bir parçaya tam metinden daha yüksek puan verebiliyordu; yönler arasında artık kelime sayısıyla seçiliyor.
- **Ölçümler (bu makinede):** OCR sayfa başına 0,25–0,4 sn (yön düzeltmesi gerekirse 1,3–2,5 sn). 20.000 satır × 5 sütunluk Excel 5,6 sn'de 500 önizleme sayfası. Word/PowerPoint/metin < 0,1 sn.
- **Yeni hatalar:** `DOCUMENT_UNREADABLE`, `DOCUMENT_ENCRYPTED`, `DOCUMENT_NO_TEXT`, `OCR_UNAVAILABLE` (kurulum komutunu söylüyor), `LEGACY_FORMAT` (iki yolu söylüyor: yeni biçimle kaydet ya da LibreOffice kur). PDF'in eski kodları (`PDF_*`) aynen duruyor.
- Doğrulama: `tests/unit/test_formats.py` 34 test (OCR testleri dil dosyası yoksa atlanır); bütün test seti 283 geçti; ruff ve mypy temiz.

### 2026-12-13 · F10.1 Faz 10 planı, OCR kurulumu, bağımlılıklar
- **İstek (Hasan):** proje yalnız PDF okuyordu. "Akıllı doküman analizi" taranmış PDF, Word, PowerPoint ve güncel biçimlerin çoğunu ayırt etmeden okumalı; bilgiyi kaynağıyla vermeli ve yorumlayabilmeli. Eksik görülen her şey de eklenmeli.
- **Plan:** PLAN §8'e Faz 10 (8 adım), §2 kapsam, §10'da B1/B2 kapandı, §11'e K-29–K-33 eklendi.
- **Denemeler (kod yazmadan önce, scratchpad'de üretilen örneklerle):** MuPDF 1.28'in kendi Office okuyucusu DOCX'te tabloları hücre hücre düzleştirdi ve sayfa sonlarını yok saydı. PPTX'te 4 slaytı tek sayfaya yığdı, konuşmacı notlarını almadı. XLSX'te yalnız sayıları okuyup metin hücrelerini kaybetti. Bu yüzden yapı okuyucuları seçildi ve önizleme kendi HTML → PDF dizgimizle üretilecek (K-30). PyMuPDF Story'de sayfa sonu (`page-break-before`) ve blok → sayfa eşlemesi (`element_positions`) çalışıyor. WebP'yi MuPDF açamıyor (Pillow ile çevrilecek); GIF, TIFF ve BMP açılıyor.
- **OCR (K-31):** PyMuPDF'in gömülü Tesseract'ı, `tur+eng`, 300 dpi. Taranmış Türkçe örnek (PDF, PNG, JPG) birebir doğru okundu, sayfa başına 0,3–0,7 sn. `fast` ve `best` aynı sonucu verdi; gerçek taramalarda daha doğru olduğu için `best` seçildi. Dil dosyası kullanıcı klasöründeyken "Failed loading language" hatası verdi (Tesseract Windows'ta "Hasan PÖL" yolunu açamıyor); `C:\AI\tessdata`'da çalıştı.
- **Kurulum:** `scripts/setup-ocr.ps1` dosyaları sabit etiketten (tessdata_best 4.1.0) indiriyor ve SHA-256 ile doğruluyor. Tekrar çalıştırılınca yeniden indirmiyor, ASCII olmayan yolu reddediyor. Bir tuzak bulundu: PowerShell'in `-match` işleci büyük/küçük harf duyarsız çalıştığı için `[^\x00-\x7F]` deseni "K" harfini (Kelvin işaretiyle eşleşerek) ASCII dışı sayıyordu; `-cmatch` kullanıldı.
- **Bağımlılıklar (K-32):** python-docx 1.2.0, python-pptx 1.0.2, openpyxl 3.1.5, pillow 13.0.0; bunlarla birlikte lxml, et_xmlfile ve xlsxwriter da geldi. `requirements.lock` güncellendi. Ayarlar: `tessdata_dir`, `ocr_languages`, `ocr_dpi`, `ocr_min_chars`, `libreoffice_path`, `table_max_rows`, `table_rows_per_page`; `.env.example` güncellendi. LibreOffice bu makinede kurulu değil; eski biçimler için isteğe bağlı.
- Doğrulama: `check.ps1` 8/8 (ruff'ta bir uzun satır düzeltildikten sonra).

### 2026-12-13 · K-28 Commit atıfları ve GitHub hazırlığı
- **İstek (Hasan):** proje GitHub'a private yüklenecek; yazar ve ortak yazar olarak yalnız Hasan görünecek, AI aracı adı geçmeyecek.
- **Geçmiş:** 94 commit'in hepsinin yazarı ve işleyeni zaten Hasan Pöl'dü; 65 commit mesajında `Co-Authored-By` ve 2'sinde `Claude-Session` satırı vardı. Hasan'ın onayıyla bir kerelik `git filter-branch --msg-filter` ile yalnız bu satırlar silindi (AGENTS.md'deki "geçmiş yeniden yazılmaz" kuralına tek istisna, PLAN K-28). Öncesinde tam yedek alındı (`git bundle`, doğrulandı); GitHub yüklemesi doğrulandıktan sonra Hasan'ın isteğiyle silindi. Doğrulama: HEAD ağacı önce/sonra aynı (`a47c4f1`), 94/94 commit'in tarih ve konusu birebir, kalan atıf satırı 0, 12 etiket yeni commit'lere taşındı. Commit kimlikleri değişti; belgelerdeki üç eski kimlik güncellendi (`61c8609→ddb72b0`, `1b51536→fb1f506`, `6c35e89→37fbb8f`).
- **İçerik:** günlük başlıklarından ve iki sonuç notundan ajan adı kaldırıldı (yerine kimse yazılmadı). `CLAUDE.md` git'ten çıkarıldı, `.gitignore`'a eklendi; makinede durur, ajan kuralları yine yüklenir. `docs/archive/v1/` salt okunur olduğu için değişmedi.
- **Kural:** AGENTS.md'ye "commit mesajına AI atıf satırı eklenmez" eklendi.
- **GitHub:** private depo `hasanpol/akilli-dokuman-analizi` açıldı; `main` ve 12 etiket yüklendi (`git ls-remote` ile doğrulandı, `main` = `da57c72`). Uzak depo: `origin`.

### 2026-12-12 · F9.6 `v2.0.0` ve Faz 9 kapanışı
- **F9.5 kapandı:** Hasan iki elle provayı (K-26 erişilebilirlik turu ve T1–T8/S1–S8 dahil) kendi cihazında yaptı ve onayladı. `docs/Demo_Senaryosu.md` prova listesi işaretlendi. Provalarda çıkan üç bulgu aynı gün düzeltilmişti: PDF önizlemesi (IDM, blob adresi), arayüz cilası (K-27), görünmez sohbet menüsü ve cam balonlar. Temiz kurulum ve teknik prova ×2 daha önce ajan tarafından yapılmıştı.
- `docs/walkthrough/faz9.md`'ye arayüz cilası bölümü eklendi (CSS cam katmanı, akıcı yazım, `asChild` hatası).
- Doğrulama: `check.ps1` 8/8 (sonuç aşağıdaki commit öncesinde alındı). Etiketler: `v2-faz9`, `v2.0.0`. Uzak depo tanımlı değil; etiketler yalnız yerelde.

### 2026-12-12 · F9.5 prova bulgusu: sohbet menüsü ve cam balonlar (K-27)
- **Hata:** kenar menüsündeki ⋯ menüsü açılınca hiçbir şey görünmüyordu (Hasan: "sohbet silme seçeneği yok"). Neden: tetikleyici vendor `GlassDropdownMenuTrigger`'a `asChild` ile verilmişti; bu modda cam açılma animasyonunun çapası (`GlassPopupAnchor`) çizilmiyor, animasyon döngüsü hiç başlamıyor ve listenin opaklığı (`--glass-out`) 0'da kalıyor. "Yeniden adlandır" ve "İndir" de görünmüyordu. **Düzeltme:** vendor'un kendi cam tetikleyicisi kullanıldı (satıcı koduna dokunulmadı), satıra sığan 30 px daireye CSS ile indirildi; menü sağa hizalı, simgeli, ayraçlı, "Sohbeti sil" kırmızı. Onay penceresinin düğmeleri vendor `DialogClose` varyantlarıyla (sil: destructive, kaydet: yeşil). Cam tuvali düğmeden taştığı için kenar listesinde yatay kaydırma çubuğu çıkıyordu; `.lists` yatay taşmayı gizler.
- **Mesaj balonları** Dokümanlar kartlarıyla aynı cam (`glass-panel`): kullanıcı yeşil cam, asistan nötr cam, köşe biçimleri konuşma yönünü gösterir, küçük avatar + ad. Yalnız yeni gönderilen mesaj süzülerek gelir (kayıttan yüklenen ya da akışı biten mesaj yeniden doğarken titremez). Sohbet başlığı ortada, simgeli cam baloncuk; uzun başlık kısaltılır.
- **Akıcı yazım:** `useSmoothText` akan cevabı her karede açar (kalanın 1/10'u, en az 1 harf; geride kalınca hızlanır, akış bitince metnin tamamı hemen). İlk token'a kadar üç nokta, akış boyunca sonda yanıp sönen yeşil imleç ve balonda hafif ışıma. Hareketi azalt tercihinde yumuşatma kapalı. Kaydırma takibi içerik boyunu da izler (`ResizeObserver`), yani yumuşak açılan metin en altta kalır.
- Doğrulama: `check.ps1` **8/8**; Vitest 31 (`useSmoothText.test.tsx` +2); bütçe ilk JS 267.575 / 300.000, tüm JS 351.321 / 400.000 bayt. Görsel: ajanın kendi sunucusu (8010, geçici `ADA_DATA_DIR`, örnek sohbetler) ve **ayrı geçici profilli** başsız Chrome (CDP; kullanıcının tarayıcısına karışmadı). ⋯ tıklanınca liste opaklığı 1, üç seçenek görünür, "Sohbeti sil" onay penceresini açıyor; kenar listesi taşması gizli; balon ve başlık ekran görüntüleriyle kontrol edildi. Sunucu ve Chrome kendi PID ağaçlarıyla kapatıldı, geçici veri silindi. Akış animasyonu model gerektirdiği için tarayıcıda değil birim testiyle doğrulandı.

### 2026-12-12 · F9.5 prova bulgusu: arayüz cilası (K-27)
- **Hasan'ın isteği (ekran görüntüleriyle):** sohbet kutusu ortada değil altta olsun; odakta çıkan yeşil dikdörtgen kalksın, yerine hafif yeşil bir ışıma gelsin; imleç ve tıklamada yumuşak cam tepkisi; composer'daki ikinci model seçici kalksın (kenar menüsünde zaten var); "Sohbetler" ve "Kütüphane" başlıkları yeşil cam baloncuk; Dokümanlar ve Laboratuvar sayfalarında cam eksikleri giderilsin, "PDF seç" ve "Sil" sağa yaslansın; Laboratuvar etiketleri yeşil cam baloncuk, "Aday sayısı" ve "Kapsam" alt alta ve biraz aşağıda.
- **Karar K-27 (PLAN §11):** büyük kabuk yüzeyleri WebGL cam olarak kalır; düğme, baloncuk, alan, kart gibi çok sayıdaki küçük öğe için `frontend/src/styles/glass.css` (backdrop-filter + ışık kenarı + yansıma) eklendi. Neden: her küçük öğeye WebGL bağlamı açmak G2 bütçesini aşar; CSS katmanı aynı görünümü sıfır WebGL maliyetle verir. Satıcı koduna dokunulmadı.
- **Yapılanlar:** composer en altta (`margin-top: auto` + sticky), boş sohbette karşılama ortada ve örnek soru çipleri kutuyu doldurur; kutu yazdıkça büyür (240 px'e kadar); odakta dikdörtgen yerine yeşil kenar + alttan yayılan yumuşak ışıma; model seçici composer'dan çıktı (BİLGE lisans satırı kaldı). Kenar menüsü: başlıklar cam baloncuk, satırlar cam hover, seçili doküman yeşil cam. Dokümanlar: yükleme alanı cam panel, solda simge + metin, en sağda "PDF seç", sürükle-bırakta yeşil vurgu; satırlarda "Sil" en sağda kırmızı cam (erişilebilir ad: "<dosya> dokümanını sil"); silme penceresi düğmeleri hizalı. Doküman detayı: geri düğmesi, cam sekmeler, "Sayfa" baloncuğu, PDF çerçevesi, arama alanı simgeli. Laboratuvar: üst satır sorgu · model · parça, altında aralıklı yığın aday sayısı → kapsam (cam çipler), "Ara" sağda; sonuç kartları ve ayrıntı panelleri cam; "Sayfayı aç" artık sayfa yenilemeden (`Link`). Kullanılmayan eski `.document-page/.lab-page input/button` kuralları silindi. Yeni bağımlılık yok (simgeler zaten kurulu `lucide-react`).
- **Ek (Hasan'ın isteği):** arka plan sade duruyordu. `body::after` ile fotoğrafın üstüne köşelerde dört çok hafif marka yeşili radyal ışıma eklendi (opaklık 0,07–0,16; orta okuma alanı boş). Fotoğraf, örtü ve blur aynen duruyor; hareket ve ek filtre yok. `check.ps1` 8/8.
- Doğrulama: `check.ps1` **8/8** (ruff, mypy, pytest, eslint, tsc, Vitest, build); bütçe ilk JS 267.119 / 300.000, tüm JS 350.344 / 400.000 bayt. `Composer.test.tsx` model prop'u olmadan geçiyor. Görsel kontrol Hasan'da: açık uygulamada Ctrl+F5 (tarayıcı otomasyonu kullanıcının oturumuna karıştığı için kullanılmadı).

### 2026-12-12 · F9.5 prova bulgusu: PDF önizlemesi beyaz (IDM)
- **Hasan'ın provası:** Dokümanlar → önizleme beyaz kaldı, Internet Download Manager "Cannot transfer the download to IDM, Error 0x80040154" verdi. Sunucu doğru yanıt veriyor (`curl`: 200, `application/pdf`, `content-disposition: inline`). Neden: IDM'in tarayıcı eklentisi PDF türündeki yüklemeleri yakalayıp indirme olarak almaya çalışıyor; iframe boş kalıyor, IDM'in COM bileşeni kayıtlı olmadığından aktarım da başarısız. Başsız Chrome testlerinde eklenti olmadığı için görünmemişti.
- **Düzeltme:** `frontend/src/lib/pdf.ts`: PDF `fetch` ile alınıp `blob:` adresinden gösterilir (oturum boyunca doküman başına bir kez indirilir). Önizleme iframe'i, "PDF'i ayrı sekmede aç", atıf rozetleri ve "Kaynak sayfayı aç" bunu kullanır. Yeni sekme tıklama anında açılır, adres veri gelince verilir (açılır pencere engelleyicisi). Ctrl/orta tık tarayıcıya bırakılır. Yükleniyor ve Türkçe hata durumu eklendi. Backend değişmedi, yeni bağımlılık yok.
- Doğrulama: `pdf.test.ts` 4 test (tek indirme, sekme anında açılır ve `#page=8`, hata → sekme kapanır + Türkçe mesaj, değiştirici tuşlar). `check.ps1` 8/8: 249 Python, 29 Vitest; bütçe ilk JS 267.098 bayt. Gerçek görüntü doğrulaması Hasan'da: başsız Chrome denemesi kullanıcının açık Chrome oturumuna yönlendi ("Mevcut tarayıcı oturumunda açılıyor"), bu yüzden tarayıcı otomasyonu bırakıldı. Geçici sunucu (8010) PID ağacıyla kapatıldı.

### 2026-12-12 · F9.5 [yarım] Temiz kurulum ve teknik prova
- **Temiz kurulum:** `git clone` → "Hasan PÖL" (Ö + boşluk) içeren geçici klasör; README adımları birebir: venv 12 sn, `pip install -r requirements.lock` + `-e backend[dev] --no-deps` çıkış 0, `npm ci` çıkış 0 (332 paket); toplam ~4,5 dk. Stderr'de yalnız pip sürüm bildirimi ve eslint deprecation uyarısı. Klonda `check.ps1` **8/8** (248 passed + 1 skipped: v1 arşivi temiz kurulumda yok, beklenen; 25 Vitest).
- Klondan `cmd /c Baslat.bat -Port 8020 -NoBrowser` (`.env` yok, klonun boş `data/`'sı): ilk derleme dahil **12,8 sn**; health ok, ollama true, llama_server missing (beklenen); `/`, `/chat`, `/favicon.ico` 200.
- **Teknik prova ×2** (Demo 2–6. adımlar API üzerinden; 2. turdan önce dokümanlar silindi): yükleme 8,0 / 7,8 sn, 4 s·18 p ve 28 s·168 p; 3B ilk soru 5,3 / 5,0 sn (model yükleme), devam sorusu ilk token 0,49 / 0,58 sn, "başkent" sorusu `not_found` iki turda; 8B'ye geçişte ilk token **20,0 / 19,8 sn** (model değişimi); kaynak PDF s. 8 200 application/pdf. İki turda cevaplar aynı. Sunucu ağacı kendi PID'iyle kapatıldı; klon silindi.
- **Bulgu ve düzeltme:** 3B/8B cevaplarında `[n]` atıfı yok (prova `citations: []`; F8 koşularında 3B 0/63, 8B 0/63, BİLGE 29/63). Atıf isteyen istemler Q6'yı geçemediği için varsayılan `rag_chat@v1` (K-20); bu bir gerileme değil, belgelerdeki iddia yanlıştı. README, RESULTS karşılaştırma tablosu ve Demo 3./6. adım ile hazır cevap düzeltildi: kaynak, cevap altındaki "Kullanılan parçalar" panelinden "Kaynak sayfayı aç" ile gösterilir. Demo hazırlığına 8B geçişinin ~20 sn sürdüğü notu eklendi.
- **Kalan (Hasan):** `docs/Demo_Senaryosu.md` sonundaki prova listesiyle iki elle prova (K-26 erişilebilirlik ve T1–T8/S1–S8 dahil). Sonuç buraya yazılınca F9.5 kapanır, F9.6 `v2.0.0` etiketi atılır.

### 2026-12-12 · F9.4 Belgeler
- `README.md` v2'ye göre baştan yazıldı: ne yapar, 3 model, ölçüm özeti, gereksinimler, kurulum (`requirements.lock` + `-e --no-deps`, `npm ci`, model pull, `.env`), `Baslat.bat`, yedekleme, geliştirme komutları, sorun giderme, sınırlılıklar, BİLGE atfı.
- `docs/ARCHITECTURE.md`: katmanlar ve paketler, bir sorunun yolculuğu, doküman ekleme, veri, VRAM, API (route listesi koddan doğrulandı), arayüz, değerlendirme, kalite.
- `docs/Demo_Senaryosu.md` v2 (~7 dk, 9 adım, hazır cevaplar, F9.5 prova kontrol listesi + K-26 elle erişilebilirlik maddeleri). BİLGE tanımı lisans notuna göre: TÜBİTAK BİLGEM yayımı, resmî olmayan GGUF, onay ima edilmez.
- `docs/walkthrough/faz9.md` (tek port, başlatıcı, yedekleme, v1 emekliliği, jüri soruları); walkthrough dizini tablo hâline getirildi. `RESULTS.md`'ye rapor için v1 → v2 yapısal karşılaştırma tablosu; v1 satırları `v1-streamlit` koduna karşı doğrulandı (v1 cevabı da `st.write_stream` ile akıtıyordu, tablo buna göre düzeltildi). `backend/README.md` kurulum satırı güncellendi.

### 2026-12-12 · F9.3 Legacy emekliliği
- `git rm -r Kod .streamlit requirements.txt` ve git'teki 36 `Veri/` dosyası. Önce hash karşılaştırması: 35'inin birebir kopyası `eval/`'de; `Veri/devam_test_seti.csv`'nin `eval/datasets/devam_seti.csv` sürümü aynı satırlara `dokuman`/`kanit` sütunu eklenmiş hâli. Hepsi `v1-streamlit` etiketinde.
- **Git dışı v1 verisi silinmedi:** `Veri/{vektor_db,dokumanlar,sohbetler,kayit.csv,kayit_faz2.csv}` → `data/v1-arsiv/` (git dışı). 11 dosyanın SHA-256'sı taşıma öncesi/sonrası aynı. Sohbetler ve PDF F4.4'te zaten `data/`'ya göç ettirilmişti. `migrate-v1 --source` varsayılanı `data/v1-arsiv`.
- `Notlar/` → `docs/archive/v1/` (git mv). `Gorseller/cu_logo.webp` brand'deki kopyasıyla aynı (md5) → silindi; `kampus.png` (özgün, 3 MB, pakete girmez) → `frontend/src/assets/brand/`; `cu_logo.ico` → `frontend/public/favicon.ico` + `index.html`'de `<link rel=icon>` (F9.1 turundaki `/favicon.ico` 404'ü giderildi; dist'te var). Masaüstü kısayolunun simgesi eski `Gorseller` yolundaydı → yeni favicon yoluna güncellendi (hedef `Baslat.bat` değişmedi).
- Kök `.venv` (v1, K-11) silindi; kullanan süreç yoktu. `.gitignore` v1 bölümü kaldırıldı. AGENTS.md legacy kuralı, v1 arşiv yolu ve ortam satırı güncellendi.
- Kontrol: ilk `check.ps1` 7/8 → `ruff format` iki dosya: `cli.py` (yeni varsayılan) ve F8.7'de eklenen `f8_v1_ayni_ortam.md` içindeki Python bloğu (ruff Markdown kod bloklarını da biçimler; F8.7 commit'i bu yüzden format kontrolünü geçmiyordu). Düzeltildi. `test_gercek_v1_kutuphanesi_salt_okunur_okunur` eski yolda atlanıyordu → `data/v1-arsiv` (salt okunur). Son `check.ps1` 8/8: 249 Python, 25 Vitest.
- Ağaç §4.3 ile karşılaştırıldı: uyumlu; ek olarak `frontend/public/` (favicon). Eksik `docs/ARCHITECTURE.md` ve `docs/Demo_Senaryosu.md` F9.4'te. README hâlâ v1'i anlatıyor → F9.4.

### 2026-12-12 · F9.2 Başlatıcı ve yedekleme
- `Baslat.bat` (ad aynı, CRLF) artık `scripts\start.ps1`'i çağırır; v1 Streamlit'i açmaz. v1 F9.3'e kadar elle açılabilir: `.venv\Scripts\python -m streamlit run Kod\arayuz.py`.
- `start.ps1` (UTF-8 BOM + CRLF, ayrıştırma hatası 0): venv kontrolü; `frontend\dist` yoksa ya da `frontend/src`, `index.html`, `package.json`, `experiments.csv` daha yeniyse npm ile derler (~2 sn; Node yoksa eski derlemeyle devam eder); `.env`'deki `ADA_OLLAMA_HOST`'u yoklar, kapalıysa `ollama serve`'ü gizli başlatır (20 sn); uygulama portta zaten açıksa yalnız tarayıcıyı açar; port başka süreçteyse PID'iyle uyarır; uvicorn aynı konsolda çalışır, hazır olunca tarayıcı açılır, pencere kapanınca sunucu da kapanır. BİLGE'yi backend kendisi açar.
- Hata ve düzeltme: PS 5.1'de `Stop` ayarı npm'in stderr'deki Vite uyarısını hata sayıp betiği durdurdu (derleme bitmişti). `Invoke-Npm` çağrı süresince `Continue` kullanır, başarıyı çıkış kodu belirler; yeniden sınandı.
- Kabul (geçici ADA_DATA_DIR, port 8010, `-NoBrowser`): `cmd /c Baslat.bat` → health 200 **5,6 sn** (≤ 10 sn); `/chat` 200. İkinci çalıştırma "zaten açık" 0,5 sn. src dokunulunca yeniden derleme 1,9 sn, çıkış 0. Masaüstü kısayolu `Akıllı Doküman Analizi.lnk` → `C:\Bitirmeprojesi\Baslat.bat` (değişmedi). Süreç ağacı (cmd → powershell → python ×2) kendi PID'iyle `taskkill /T` ile kapatıldı.
- `backup-data.ps1`: veri klasörünü uygulamanın kendi ayarından okur; uygulama açıkken çıkış 2 ve uyarı (sınandı); kapalıyken `ada-data-<tarih>.zip` (app.db, -wal/-shm, chroma, logs; 5 kayıt) sınandı. `backups/` `.gitignore`'da. Gerçek `data/` yedeklenmedi.

### 2026-12-12 · F9.1 Üretim modu
- `app/api/frontend.py`: `frontend/dist/index.html` varsa `/assets` statik (uzun önbellek, `immutable`), dist kökündeki dosyalar ve geri kalan bütün GET adresleri `index.html` (`no-cache`; React Router derin bağlantı/yenileme). `/api/…`, `/docs`, `/redoc`, `/openapi.json` asla index'e düşmez; uzantılı olmayan dosya 404; `..` ile dist dışına çıkılamaz. dist yoksa yalnız API. Ayar `ADA_FRONTEND_DIST` (varsayılan `<kök>/frontend/dist`), `.env.example` güncellendi. Yeni bağımlılık yok (StaticFiles Starlette'te).
- Testler: `tests/api/test_frontend.py` 11 test. Kök conftest `ADA_FRONTEND_DIST`'i olmayan geçici klasöre yönlendirir: ilk denemede gerçek `dist` varken iki eski test yakalayıcı rotaya takıldı (test sonradan rota ekliyordu); artık testler derleme durumundan bağımsız. Backend 249 passed, ruff/format/mypy temiz.
- Kabul: `npm --prefix frontend run build`, ardından yalnız uvicorn (port 8010, geçici ADA_DATA_DIR, Node süreci yok): 2,5 sn'de hazır; `/`, `/chat`, `/documents`, `/lab` 200 text/html; paket JS 200 + immutable; `/api/yok` 404. Başsız Chrome üç rotada başlıkları çizdi (Sohbet / Dokümanlar / Laboratuvar), nav 1; tek `role=alert` UI SDK'nın boş duyuru alanı. Sunucu kendi PID'iyle kapatıldı.

### 2026-12-12 · F8.5 kabul + F8.4 + F8.7 Faz 8 kapanışı
- **Q2 kök nedeni:** Ollama `server*.log`/`upgrade.log`: 12 Aralık 07:18'de kendiliğinden 0.40.21 → 0.40.22. F2 (`v2_esdeger`, 02:40) öncesinde, F8 (`f8_dense`, 15:13) sonrasında. `git diff ddb72b0 fb1f506` dense yolunda davranış değişikliği yok; parça 186, `index_version` aynı.
- **Aynı ortamda v1:** `Kod/olcum.py` fonksiyonları kök `.venv` ile bellekteki Chroma'da çalıştırıldı (Veri/'ye yazılmadı, `git status` temiz): R@1/2/4/6/8 = 0,70 / 0,89 / 0,95 / 0,96 / 0,98, 11,6 sn. Kanıt sıraları `f8_dense.csv` `kanit_sirasi` ile **57/57 aynı**. Kayıt: `eval/results/f8_v1_ayni_ortam.md`, `experiments.csv` satırı `f8_v1_kod_ayni_ortam`.
- **Kararlar (PLAN §11, kullanıcıya bildirildi):** K-24 kapılar aynı ortamdaki v1 ile karşılaştırılır → Q2 geçti (0,70 = 0,70); arama ve varsayılanlar değişmedi. K-25 Q6 sohbet modelleri içindir, BİLGE Q10 ile (soru 39'u F3'te de kaçırmıştı). K-26 F8.4/Q12 elle tur F9.5 demo provasına taşındı (kullanıcı "Faz 9'a geç" dedi); kontrol listesi `docs/accessibility-faz8.md` sonunda. Yeni risk R14 (Ollama otomatik güncelleme).
- `scripts/check.ps1` 8/8: 238 Python (9 seçilmedi), 25 Vitest; build bütçesi ilk JS 266.962 / tüm JS 347.088 / görsel 219.966 bayt. F8.6 Playwright isteğe bağlıydı, atlandı (yeni bağımlılık yok).
- RESULTS, walkthrough ("sayı düştü ama kod suçsuzdu" dersi) güncellendi. Etiket `v2-faz8`.

### 2026-12-12 · F8.5 regresyon sonuçları — kabul açık
- Üç model ×63 soru tamam, `h2` hakemle puansız 0: 3B 90/114 (v1 91, §5.4 ±2 toleransı), 8B 98/114 (v1 97), BİLGE 65/114. Gerçek yok: 6/6, 6/6, 5/6; yanlış yok: 4/57, 5/57, 10/57. TTFT medyanları 499/924/2052 ms. Durmayan cevap her modelde 0. BİLGE Q6 istisnası açıkça raporlandı. F3'te 8B/BİLGE hibritle ölçülmüştü, şimdi varsayılan dense kullanıldı.
- Komutlar: `python -m eval.runners.generation run --label f8_gen_<3b|8b|bilge> --model <ministral-3b|ministral-8b|bilge-9b> --prompt <rag_chat@v1|rag_base@v1> --retriever dense`; ardından `judge --labels f8_gen_3b f8_gen_8b f8_gen_bilge --judge-prompt h2`. Özet `eval/results/f8_generation_summary.csv`; eski özet değiştirilmedi.
- `followup --label f8_followup_dense --retriever dense`: 9/10, kontrol ihlali 0/2, 9,6 sn (arama düzeyi). Gerçek 112 sayfa pytest: **15,4 sn / 672 parça**, 1 passed. Q9 geçti.
- Q2 aynı ayarla tekrarlandı: R@1 0,70, R@2 0,89, R@4 0,95; 8,3 sn. Teşhis için yalnız süreç ortamında `ADA_EMBED_NUM_GPU=0`: R@1 0,72, R@2 0,89, R@4 0,95; 30,8 sn. Yürütme donanımının etkisi var, tam alt katman nedeni kanıtlanmadı. CPU varsayılan yapılmadı; üretim/Q9 bu ayarla ölçülmedi. `.env`, arama ve istemler değişmedi.
- `docs/RESULTS.md` ve `docs/walkthrough/faz8.md` yazıldı. Son `scripts/check.ps1` 8/8: 238 Python, 25 Vitest. Yeni CSV satırları sonrası `npm --prefix frontend run build`: ilk JS 266.964, toplam JS 347.003 bayt gzip; en büyük görsel 219.966 bayt; üç bütçe geçti. `git diff --check` temiz.
- Kendi başlatılan BİLGE sunucusu runner finally içinde kapandı. Kalan llama-server PID 29280'in ebeveyni Ollama PID 20784; kullanıcı Ollama sürecine dokunulmadı. Tarayıcı kabul süreçleri kendi PID'leriyle kapandı. Bütün ölçümler geçici kütüphanede.
- **Kalan:** varsayılan Q2 gerilemesini çözen adayın tam üretim/performance kapısından geçmesi; BİLGE Q6 sınırlılığının çözümü veya plan kararının açıklaştırılması; `docs/accessibility-faz8.md` elle kontrolü ve önceki T1–T8/S1–S8/Q12 kabulü. F8.4/F8.5 kutuları açık; F8.7 ve `v2-faz8` etiketi oluşturulmadı. Faz 9'a geçilmedi.

### 2026-12-12 · F8.5 ölçüm ara kaydı
- `f8_dense`: 63 soru/57 ölçülen, 186 parça; R@1/2/4/6/8 = 0,70 / 0,89 / 0,95 / 0,96 / 0,98, MRR 0,818. Eski eşdeğerlik koşusundan yalnız soru 1 (1→2) ve 9 (2→3) sıraları farklı. Q2 geçmedi; neden henüz kanıtlanmadı.
- `f8_gen_3b`: 63 cevap CSV'ye kaydedildi; gerçek yok 6/6, yanlış yok 4/57, TTFT medyan 499 ms, p90 591 ms; puanlama bekliyor. Komut kayıt sonundaki konsol ok karakteri nedeniyle cp1254 hatası verdi; CSV 63 satır doğrulandı. Sonraki koşular `PYTHONIOENCODING=utf-8`.
- 8B ve BİLGE ölçümleri ile hakem, devam seti ve 112 sayfa performansı tamamlanacak. Rapor `docs/RESULTS.md`; eski sonuçlar yeni ölçüm olarak kullanılmaz. F8.6 isteğe bağlı Playwright atlandı; mevcut Chrome turu yeterli duman kontrolü sağlar, tam elle kabul yerine geçmez.

### 2026-12-12 · F8.4 Erişilebilirlik denetimi
- Atlama bağlantısı, akan cevap canlı bölgesi, ilerleme adları, tablo başlığı/sütun kapsamı, genel azaltılmış hareket desteği eklendi. `docs/accessibility-faz8.md` kontrol listesi ve açık maddeleri içerir.
- Chrome, geçici ADA_DATA_DIR: 3 rotada adsız görünür düğme/alan 0; yatay taşma yok (1440 px); WebGL kapalı bağlam 0, dış kaynak 0; reduce geçiş 0,00001 sn; atlama hedefi main-content. Temel kontrast çiftleri 16,32 / 10,77 / 6,41:1.
- `scripts/check.ps1` 8/8: 238 Python, 25 Vitest. **Kullanıcı elle doğrulamalı:** tam klavye/ekran okuyucu turu, cam üstü bütün durumların kontrastı, %200 büyütme ve mobil. Tam kabul sağlanmadığından F8.4 kutusu açık tutuldu; ölçüm yapılabilen F8.5'e devam edilir.

### 2026-12-12 · F8.3 Performans bütçesi
- ChatPage, DocumentsPage, DocumentDetail ve LabPage React.lazy/Suspense ile rota bazında ayrıldı. Yüklemede Türkçe durum ve başlık gösterilir.
- `npm --prefix frontend run build`: başlangıç JS 266.911 / 300.000 bayt gzip; bütün JS 346.743 / 400.000 bayt gzip; en büyük WebP 219.966 / 250.000 bayt. Önceki tek giriş paketi Vite ölçümüyle 326,78 kB gzip, yeni 269,42 kB (yaklaşık %18 azalma). Script Node gzip ölçer; Vite ile sıkıştırma farkı olabilir.
- Bütçe `frontend/scripts/check-budget.mjs` ile her build'de zorunlu; statik import bağımlılıkları başlangıç toplamına dahil, dinamik rotalar toplam bütçede. Görseller zaten yerel optimize WebP, tekrar kayıplı dönüştürülmedi. Fontlar yerel. Yeni paket yok.
- `scripts/check.ps1` 8/8, 238 Python + 25 Vitest. Vite'nin ham 500 kB uyarısı ortak cam/React paketi için sürüyor; aktarım bütçesi geçti.

### 2026-12-12 · F8.2 Hata tatbikatları
- Kontrollü hata enjeksiyonu: Ollama erişilemiyor, model eksik, BİLGE sağlayıcısı token sonrası çöküyor; Türkçe mesaj/kod, sorunun ve yarım cevabın SQLite'da korunması doğrulandı. Gerçek kullanıcının sunucusu kapatılmadı; süreç öldürme yerine sağlayıcı hatası enjekte edildi.
- Backend bağlantı hatasında composer soruyu korur; akış koparsa eldeki cevap ekranda kalır. Gönderme sırasında ikinci submit engellenir. Yeni sohbet oluşturulamazsa soru kaybolmaz.
- `scripts/check.ps1`: 8/8, 238 Python ve 25 frontend testi. API istemcisi sunucu metnini değiştirmez; akış hatası yeniden denemeye izin verir.

### 2026-12-12 · F8.1 Test kapsamı
- `backend` içinde `.venv/Scripts/python.exe -m pytest -m 'not ollama and not bilge' --cov=app.rag --cov=app.services --cov-report=term-missing --cov-report=json:../eval/results/f8-coverage.json`: 236 test, toplam dal dahil %97; kapsamdaki her modül en az %93. Çekirdekte ≥ %80 kapısı geçti. Ham rapor depoda.
- Composer boş soru, Shift+Enter/Enter, üretimde ikinci soru ve Durdur testleri; akışta Türkçe hata, kalıcı sohbeti yenileme, çift gönderim engeli ve anlık iptal testi. Frontend 24 test geçti.
- `scripts/check.ps1` 8/8 başarılı (236 Python, o koşuda 23 Vitest); iptal testi korunduktan sonra `npm --prefix frontend run test` 24/24 geçti. Yeni bağımlılık yok.

### 2026-12-12 · F7.4 Faz 7 kapanışı
- Doküman yönetimi, PDF/metin/parça ayrıntısı ve Laboratuvar tamamlandı. Başarısız işler için dosya bazında tekrar deneme eklendi; sayfa yenilenmişse dosyanın yeniden seçilmesi istenir. Yeni bağımlılık yok. Backend ve legacy değiştirilmedi.
- `scripts/check.ps1`: 8/8 başarılı, 236 Python testi (9 seçilmedi), 20 Vitest testi; Vite build başarılı. Ana JS 982,78 kB (gzip 326,72 kB); mevcut 500 kB paket uyarısı ve Chroma deprecation uyarısı sürüyor.
- Geçici `ADA_DATA_DIR`, veritabanı/PDF kopyası ve headless Chrome ile kabul: `ada-phase5-live.py documents snapshot` + `ada-f7-test.js`. Bozuk PDF POST 202 ardından `PDF_UNREADABLE`; belge/PDF/metin GET 200, 28 metin sayfası; önizleme adresi `#page=1`; Laboratuvar tablosu 27 deney satırı. İlk denemede test kopyasında PDF eksikti; kopya düzeltilerek tekrarlandı. Gerçek data'ya yazılmadı; geçici sunucu ve tarayıcı süreçleri test sonunda kapandı.
- CSV'de tırnaklı alanlar ve metin vurgusunda özel karakter/HTML güvenliği test edildi. Kod anlatımı: `docs/walkthrough/faz7.md`.
- **Kullanıcı elle doğrulamalı:** 112 sayfalık yüklemede ilerlemenin görsel akıcılığı; atıftan PDF görüntüleyicide doğru sayfaya gidiş; çoklu sürükle-bırak, tekrar yükleme ve silme onayı turu; canlı indeks üzerinde Laboratuvar yöntem sonuçları/istem karşılaştırması ve jüri gösterimi. Bunlar otomatik testlerle tamamlanmış kabul edilmedi.
- Deney tablosu derleme anındaki yerel CSV'yi içerir; CSV güncellenince üretim paketi yeniden derlenir. Faz 8'e geçilmedi.

### 2026-12-12 · F7.3 Laboratuvar
- /api/search üzerinden yöntem sıraları, skorlar, süreler, seçilen parçalar ve sohbet/base istemi gösterilir. Model, kapsam, k ve aday sayısı seçilebilir. Deney CSV dosyası derlemeye yerel olarak alınır.
- scripts/check.ps1 sekiz kontrol geçti. CSV ayrıştırma ve metin vurgusu testleriyle frontend 20 test geçti.

### 2026-12-12 · F7.2 Belge ayrıntısı
- PDF önizleme, sayfa seçimi, metin ve parçalar sekmeleri, arama ve vurgu eklendi. Kaynak sayfası PDF #page adresiyle açılır.
- scripts/check.ps1 sekiz kontrol geçti, 236 Python ve 18 Vitest testi.

### 2026-12-12 · F7.1 Doküman yönetimi
- Çoklu yükleme, dosya başına iş durumu, hata metni, tekrar deneme ve onaylı silme eklendi. Silme sonrası sohbet kapsamları yeniden okunur.
- scripts/check.ps1 sekiz kontrol geçti, 236 Python ve 18 Vitest testi.

### 2026-12-12 · F6.7 Faz 6 kapanışı
- `docs/walkthrough/faz6.md` yazıldı. Sohbet listesi, Markdown mesajlar, kaynak atıfları, SSE akışı, Durdur, Yeniden üret, Kopyala, akıllı kaydırma, composer, belge kapsamı, durumlar ve Kullanılan parçalar paneli tamamlandı.
- `scripts/check.ps1` yükseltilmiş Python erişimiyle 8/8 geçti. 236 Python testi ve 18 Vitest testi geçti. Vite build başarılı. Ana JS 967 kB (gzip 323 kB) ve Vite 500 kB uyarısı devam ediyor.
- Geçici `ADA_DATA_DIR` ile Chromium ve gerçek backend üzerinde yeni sohbet POST 201, sohbet ayrıntısı GET 200, mesaj SSE POST 200 ve tamamlanmış cevap metni arayüzde görüldü. Gerçek data klasörüne yazılmadı.
- Kullanıcı elle doğrulamalı: Demo senaryosunun 1–5 adımı, gerçek PDF kapsamıyla kaynak sayfası, Durdur, Yeniden üret, Kopyala, sürükle-bırak, Ollama kapalı, BİLGE yükleniyor ve backend kapalı durumları.
- Bilinen uyarılar: Chroma deprecation uyarısı ve büyük frontend bundle. Faz 7’de dokümanlar ve Laboratuvar sayfaları yapılacak.

### 2026-12-12 · F6.6 Kullanılan parçalar paneli
- Kaynak dosya/sayfa, arama metni, puan ve alıntı düz CSS details panelinde gösterilir. Eski kayıtlardaki null skor açıklanır.
- `scripts/check.ps1` 8/8, 18 Vitest testi.

### 2026-12-12 · F6.5 Boş sohbet ve hata durumları
- Boş durum, örnek sorular, belge içinde bulunamadı, durduruldu, hata, backend kapalı, model eksik ve yükleniyor bantları eklendi.
- `scripts/check.ps1` 8/8. Ek üç durum testiyle Vitest 18/18. Görünür tarayıcıda tüm durumların elle tetiklenmesi F6.7 kabul turunda ayrıca değerlendirilecek.

### 2026-12-12 · F6.4 Cam composer ve sohbet kapsamı
- Enter/Shift+Enter ve IME ayrımı, çoklu PDF seçimi ve sürükleme, iş ilerlemesi, kapsam kutucukları, üç model ve BİLGE lisans bağlantısı. Sidebar ve yeni sohbet aynı taslak kapsamı paylaşır.
- `scripts/check.ps1` 8/8, 15 Vitest. Tip kontrolü geçti.

### 2026-12-12 · F6.3 Akış, durdurma ve mesaj eylemleri
- SSE metni anlık gösterilir; kullanıcı yukarı çıkınca alta çekilmez. Durdur AbortController kullanır. Kopyala panoya yazar. Yeniden üret mevcut API ile son soruyu tekrar gönderir ve yeni mesaj çifti kaydeder.
- `scripts/check.ps1` 8/8, 15 Vitest testi. İptal testi aynı olay turunda AbortSignal değerinin değiştiğini ve 300 ms altında kaldığını doğruladı.

### 2026-12-12 · F6.2 Markdown mesajlar ve kaynak atıfları
- react-markdown 10.1.0, remark-gfm 4.0.1. Kayıtlı sohbetler API üzerinden okunur. Atıf rozeti alıntıyı gösterir ve PDF dosyasını #page ile açar. Model kaynaklı HTML atlanır, uzak görsel yüklenmez.
- `scripts/check.ps1` 8/8, 14 Vitest testi. Atıf adresi ve HTML çalıştırmama testi geçti.

### 2026-12-12 · F6.1 Sohbet listesi bileşen doğrulaması
- Faz 5 listesi yeniden kullanıldı. Türkçe arama, Bugün grubu, etkin satır ve ayrıntı bağlantısı DOM ortamında test edildi. Yeniden adlandırma, indirme, onaylı silme gerçek API kanıtı F5.8 kaydında.
- Testing Library React 16.3.3, user-event 14.6.15, jsdom 31.2.0. `scripts/check.ps1` 8/8, 236 Python ve 13 Vitest testi geçti.

### 2026-12-12 · F5.8 Faz 5 kapanışı
- `docs/walkthrough/faz5.md` ve UTF-8 BOM/CRLF `scripts/dev-frontend.ps1` tamamlandı. Betik ayrıştırma hatası 0, tek LF 0. Son `scripts/check.ps1` çıkış 0, sekiz kontrol yeşil, 236 Python ve 11 Vitest testi geçti.
- Gerçek veritabanının geçici kopyasında belge 28 sayfa / 168 parça gösterildi. Kapsam PATCH 200, yeniden adlandırma PATCH 200, dışa aktarım GET 200, onaylı silme DELETE 204. Sohbet sayısı 3 → 2. Yazma işlemleri geçici ADA_DATA_DIR kullandı.
- Üretim derlemesi, dış DNS erişimi kapalı Chrome profilinde açıldı. Harici kaynak isteği 0. WebGL kapalıyken 0 bağlam ve 256 px genişlikte standart sıcaklık kaydırıcısı görüldü. Satıcının slider fallback eksiği uygulama sarmalayıcısında giderildi.
- DevTools Tracing (devtools.timeline, frame) ile altı 240 ms panel geçişi ölçüldü. İlk sürümde 45 fps görüldü. Panel içeriği bağlı tutulunca DrawFrame ölçümleri 137 / 71 / 139 / 137 / 140 / 140 fps oldu. Bağlam sayısı 2. Başsız Chrome ölçümüdür.
- Backend ve legacy dosyalarının `git diff v2-faz4` sonucu boş. Test sunucuları kapatıldı, 8000 ve 5195 portlarında dinleyen süreç kalmadı.
- Kullanıcı elle doğrulamalı: T1–T8 ve S1–S8 için fiziksel klavye/touchpad turu, mobil Escape ve uzun liste odağı, ekran okuyucu, tüm cam durumlarında 4,5:1 kontrast ve görünür tarayıcıda en az 55 fps. Otomatik ölçümler bu kişisel cihaz turunun yerine geçmez.
- Bilinen uyarılar: ana JS 791 kB (gzip 269 kB), Vite 500 kB uyarısı; mevcut Chroma deprecation uyarısı. F5.2 günlük güncellemesindeki PowerShell alıntı hatası ayrı takip commit ile düzeltildi.
- Faz 6 için: mesaj görünümü `sendMessage` ve `scrollToEnd` girişlerini kullanmalı. Model seçimi sohbet tercihini kaydeder. Yeni mesaj sıcaklığı kalıcı tercihten gönderilmeli.

### 2026-12-12 · F5.7 OpenAPI tipleri ve durdurulabilir SSE istemcisi
- Geçici backend ile `npm run gen:api`, openapi-typescript 7.13.0 ve HTTP 200. Sidebar tipleri üretilen şemaya bağlı. Hata mesajı ve kodu korunuyor. POST akışı AbortSignal alıyor. Yarım cevap, terminal hata, bozuk olay, UTF-8 bayt bölünmesi, CR/LF ve keep-alive test edildi. `scripts/check.ps1` 8/8, 11 Vitest.
- Chrome rota turunda Dokümanlar ilk açılış 0 px, Sohbete dönüş 250 px. Gizli topbar odak alınca y=20 px. Ana JS paketi 790 kB (gzip 269 kB), Vite boyut uyarısı veriyor.

### 2026-12-12 · F5.6 API bağlantılı sidebar ve mobil çekmece
- TanStack React Query 5.108.7, Zustand 5.1.0. Sohbet ve belge listeleri, kapsam, PDF kuyruğu, model seçimi ve sıcaklık bağlandı. Tarih gruplaması yerel takvim sınırında test edildi.
- Geçici ADA_DATA_DIR ve Chrome ile 4 liste GET 200, sohbet açma ve yeni sohbet POST 201. Ctrl+B ile 288 → 72 px. Masaüstünde 2 bağlam. 390 px emülasyonda modal odağı içinde, dış tıklamayla kapandı. WebGL kapalıyken içerik geldi. Azaltılmış harekette topbar geçişi 0 s. `scripts/check.ps1` 8/8 (5 Vitest).
- Kullanıcı elle doğrulamalı: S1–S8 görsel ve klavye turu, gerçek fotoğraf üstünde kontrast, hareket akıcılığı.

### 2026-12-12 · F5.5 Kaydırma yönüne duyarlı topbar
- `scripts/check.ps1` 8/8, 4 Vitest testi. Chrome testinde kaydırılabilir örnek içerik ile 0 px konumda görünür, 80 px konumda gizli, 76 px konumda tekrar görünür. Kapsayıcı kayması 0 px. Programatik 200 px hareket topbarı gizlemedi.
- Kullanıcı elle doğrulamalı: gerçek klavyeyle odak, sekme konumu ve işletim sistemi hareket azaltma tercihi dahil T1–T8 deneyimi.

### 2026-12-12 · F5.4 Uygulama kabuğu ve derin bağlantılar
- React Router DOM 7.18.7. Üç rota için sayfa başlığı ve kaydırma alanı. Vitest, iki ayrıntı adresini ve /lab adresini açtı. Chrome /documents/abc üzerinde Dokümanlar başlığını gösterdi. `scripts/check.ps1` 8/8.

### 2026-12-12 · F5.3 Yerel font, kampüs ve cam sarmalayıcıları
- Inter 5.3.1 ve lucide-react 1.90.0. Orijinal kampüsten 1327×1000 WebP (219.966 bayt) üretildi ve logo kopyalandı. Vitrinde 19 renk örneği, boyutlar, katmanlar ve font görüldü. Dış kaynak isteği 0.
- Font içe aktarımı paketin ana CSS girişine düzeltildikten sonra `scripts/check.ps1` 8/8 geçti.

### 2026-12-12 · F5.2 Cam bileşenleri ve geliştirme vitrini
- shadcn 4.24.1 kurulumu 38 dosya üretti. MIT başlıkları için 3.4.8 kaynak ağacı birebir kopyalandı (40 dosya, VERSION.md). UI SDK core/react 0.1.0-beta.13.
- Başsız Chrome `/dev/glass`: iki kart ve bir slider, 3 canvas ve 2 ayrı WebGL bağlamı. WebGL kapalıyken aynı metinler ve 0 bağlam. İki koşuda dış kaynak isteği 0. `scripts/check.ps1` sekiz kontrol geçti.

### 2026-12-12 · F5.1 React ve Vite geliştirme temeli
- React ve React DOM 19.3.1, Vite 8.4.2, TypeScript 5.9.3, Tailwind ve Vite eklentisi 4.3.5, React eklentisi 6.3.1. ESLint 9.39.5, typescript-eslint 8.75.0, Prettier 3.10.2, Vitest 5.1.2. Tip paketleri Node 26.6.12, React 19.3.3 ve React DOM 19.3.0.
- `scripts/check.ps1` çıkış 0. Sekiz kontrol geçti, 236 Python testi ve 1 arayüz testi geçti. `/api` vekili 8000 portuna bağlı.

### 2026-12-12 · F4.7 Faz 4 kapanışı
- **Yapılan:**
  - `docs/walkthrough/faz4.md`, Hasan için: katmandaki yer, fabrika ve yaşam döngüsü, tek hata biçimi, uç tablosu, SSE ve durdurma, yükleme kuyruğu, Laboratuvar araması, v1 göçü, CSV, testler, bulunan iki eski hata, jüri soruları.
  - ILERLEME faz özeti, etiket `v2-faz4`. Ölçüm tablosunun boş kalmış "F3 sonrası" sütunu F3.7 sonuçlarıyla dolduruldu.
- **`@ollama` regresyonu:** 7 testin 6'sı geçti; `test_devam_sorulari_arama_duzeyi` hibrit aramayı varsayıyordu, F3.7'de (K-20) varsayılan dense'e dönünce 9/10 verdi (F2.7'deki dense değeriyle aynı; Faz 4 değişikliği değil, F3.8'de `@ollama` koşulmadığı için gözden kaçmış). Test artık yöntemi açıkça veriyor: hibrit 10/10 ve dense 9/10, kontrol ihlali 0/2. Sonra **7/7** geçti (v1 eşdeğerliği dahil; okuyucudaki `is_pdf` denetimi parça sayılarını değiştirmedi).
- **Faz kabul (PLAN §8 Faz 4):**
  - Tüm uçlar testli ✅: 44 API testi, `app/api` %88–100, `app` %93 (236 test).
  - `curl` ile SSE akışı görülüyor ✅ (yükleme ilerlemesi + cevap akışı, F4.6).
  - İstemci bağlantıyı kesince üretim duruyor ✅: birim düzeyde iki ASGI yoluyla, gerçek sunucuda curl `--max-time 2.5` → `stopped`/`cancelled`, ~13 ms içinde.
  - v1 verisi taşındı ✅: gerçek `data/`'da 1 doküman (168 parça) + 2 sohbet (8 mesaj).
  - Legacy: `Kod/`, `.streamlit/`, `Baslat.bat`, `Veri/`, `Gorseller/` bu fazda değişmedi (`git diff v2-faz3` boş; göç öncesi/sonrası `Veri/` özetleri aynı). Streamlit, kullanıcı tercihi gereği ajan tarafından başlatılmadı.
  - `check.ps1` çıkış 0.
- **Faz 5'e not:**
  - Tipler: `npm run gen:api` → `http://127.0.0.1:8000/openapi.json` (işlem adları fonksiyon adları; SSE olay şemaları `components.schemas`'ta, her olayda `type` alanı).
  - Sohbet akışı POST ile başlıyor; tarayıcının `EventSource`'u yalnız GET yapar. Frontend `fetch` + akış okuyucusu (SSE ayrıştırıcı, F5.7) kullanmalı; Durdur = `AbortController` (sunucu kopmayı algılayıp `stopped` kaydediyor). Yükleme ilerlemesi GET olduğu için `EventSource` da olur.
  - Zamanlar UTC ve `Z` ile geliyor; gruplama (Bugün/Dün) tarayıcıda yerel saate çevrilerek yapılmalı.
  - CORS 5173'e açık; Vite vekili (`/api` → 8000) kullanılırsa gerekmez.
- **Commit:** `F4.7: Faz 4 kapanışı`

### 2026-12-12 · F4.6 API testleri + `dev-backend.ps1`
- **Yapılan:**
  - `scripts/dev-backend.ps1` (`-Port`, `-NoReload`): `uvicorn --factory app.main:create_app`, yalnız `backend/app` izlenerek yeniden yükleme, konsol UTF-8 (Türkçe günlük satırları bozulmasın), UTF-8 BOM'lu (PowerShell 5.1).
  - Kök `tests/conftest.py` `dispose_engines` otomatik fikstürü: testte kurulan her SQLite motoru test sonunda kapatılıyor. F2.8'den beri bilinen "unclosed database" `ResourceWarning`'leri (kapsam ölçümünde 42 tane) bitti; yalnız bilinen chromadb uyarısı kaldı.
  - CLI testi: `migrate-v1` olmayan klasörde çıkış 1.
- **Kapsam:** `app` %93 (236 test, Ollama'sız). `app/api` %88–100 (rotalar 93–100), `app/services` %93–99. Bütün uçların testi var (17 + yükleme/işler/kayıt = 23 işlem).
- **Gerçek sunucu kabulü** (`dev-backend.ps1 -NoReload`, geçici `ADA_DATA_DIR`, gerçek Ollama, curl):
  - Çoklu yükleme (112 sayfa + isg + şifreli) → 202, 3 iş; 112 sayfanın akışında 19 `progress` olayı ("sayfa 10 / 112" … "sayfa 91 / 112") → `done`; isg `done`; şifreli `failed` `PDF_ENCRYPTED` + Türkçe mesaj. 112 sayfa sıradan çıkıştan bitişe 16,7 sn.
  - Sohbet SSE: `meta` → 41 `token` → `done`, doğru cevap ("İş kazası: İşyerinde veya işin yürütümü nedeniyle…"); soğuk başlangıçta ilk token 5,0 sn (model yükleme).
  - **İstemci kopması:** uzun genel sohbet cevabı `curl --max-time 2.5` ile kesildi (158 token gelmişti, `done` gelmedi) → kayıt `stopped`, `stop_reason: cancelled`, `total_ms` 2.512,9 (kesmeden ~13 ms sonra durdu), yarım cevap kaydedildi.
  - Not: Git Bash'te curl'e komut satırından Türkçe JSON verilince gövde kod sayfasıyla bozuluyor (sunucu doğru biçimde `HTTP_400` döndü); denemelerde `\u` kaçışlı dosya kullanıldı. Tarayıcı/frontend için sorun değil.
  - `--reload` modu da açıldı (WatchFiles). İki süreç ağacı da başlatıcı PID'iyle kapatıldı; 8000/8010 boş.
- **Doğrulama:** `check.ps1` çıkış 0.
- **Commit:** `F4.6: dev-backend.ps1, test motorlarının kapanması, gerçek sunucu kabulü`

### 2026-12-12 · F4.5 Sorgu kaydı + CSV
- **Yapılan:** Sorgu kaydı F3.6'dan beri her soruda `query_logs`'a yazılıyor. `ConversationRepository.query_log_rows()` kaydı cevap mesajıyla (dış birleştirme) birleştiriyor; sohbet silinmişse kayıt yine geliyor, mesaj alanları boş. `services/query_log.py` `to_csv()`: 25 sütun (tarih_saat, sohbet/mesaj id, model, istem sürümü, sıcaklık, arama yöntemi, k, devam kuralı, soru, arama sorusu, kaynaklar "dosya – s. 3, 14", durum, cevap, arama/ilk token/model ilk token/üretim/toplam ms, token'lar, durma nedeni, indeks sürümü, hata kodu, bağlam). Ayraç `;`, UTF-8 BOM, ondalık virgül, yerel saat; `= + - @` ile başlayan hücreye baştan boşluk (Excel formül sanmasın; "- madde 1" diye başlayan cevaplar). `GET /api/logs/export.csv` (`sorgu_kaydi_YYYYMMDD_HHMM.csv`). v1'deki "Excel açıkken kayıt yazılamıyor" sorunu yok: CSV yalnız dışa aktarımda üretiliyor.
- **Kabul (Excel'de açıldı):** Örnek CSV (Türkçe karakter, çok satırlı ve `;` içeren bağlam, ondalık, `- madde`/`=1+1` ile başlayan hücreler) Excel 16'da COM ile açıldı: liste ayracı `;`, ondalık `,`; **2 satır × 25 sütun**, tarih gerçek tarih (seri 46368,587), süreler sayı (42,5 · 469,3), Türkçe karakterler ve hücre içi satır sonları doğru, `=1+1` metin olarak kaldı. Excel kapatıldı.
- **Doğrulama:** 5 yeni API testi (BOM ve başlık, her soru bir satır, cevap/durum/kaynak/bağlam, hata kodu, devam sorusu arama metni, ondalık virgül; silinen sohbetin kaydı; boş kayıt; hücre biçimleri ve formül koruması; kaynak özeti). SQLAlchemy 2.1'in `Result.tuples()` kullanım dışı uyarısı giderildi. `check.ps1` çıkış 0.
- **Commit:** `F4.5: sorgu kaydı CSV dışa aktarımı (Excel uyumlu)`

### 2026-12-12 · F4.4 `migrate-v1`
- **Yapılan:** `app/services/migration.py` + `python -m app.cli migrate-v1 [--source Veri]`.
  - Dosya adları v1 Chroma veritabanından **salt okunur** (`file:…?mode=ro`, düz SQLite; v1'in chromadb sürümüyle açıp göç tetiklememek için) okunuyor: `parmak_izi` → `dosya`.
  - `Veri/dokumanlar/*.pdf` v2 hattıyla baştan işleniyor (vektörler taşınmıyor). Ad bulunamazsa `<parmak_izi>.pdf` adıyla eklenip uyarı veriliyor.
  - Sohbetler: kimlik `v1_<v1 kimliği>` (tekrar çalıştırmada atlanır), başlık `make_title`, oluşturulma zamanı v1 kimliğinden (yerel saat → UTC), güncellenme dosya değişim zamanından; cevap durumu v2 "yok" tespitiyle, kaynaklar dosya adından v2 doküman kimliğine bağlanıyor (`score` yok, `prompt_version` "v1"), kapsam = kaynaklardaki mevcut dokümanlar. `ConversationRepository.import_conversation` tek işlemde yazıyor.
- **Bulunan hata (F1.4 şeması):** SQLite saat dilimi saklamıyor; `DateTime(timezone=True)` zamanları saat dilimsiz geri veriyordu ve API `Z`'siz yazıyordu. Tarayıcı bunu yerel saat sanıp 3 saat kaydıracaktı (sohbet grupları Bugün/Dün yanlış olurdu). `storage/models.py` `UtcDateTime` tipi: yazarken UTC'ye çevirir, okurken UTC etiketini takar. Saklama biçimi değişmedi. Test: `test_zamanlar_saat_dilimiyle_geri_okunur`.
- **Kabul (gerçek veri):** Ollama ile `migrate-v1` → gerçek `data/` ilk kez oluştu: **isg_kanunu_6331.pdf 28 sayfa / 168 parça** (v1 ile aynı), **2 sohbet, 8 mesaj**, 8,5 sn. İkinci çalıştırma: 0 eklendi, 1 + 2 atlandı. `Veri/sohbetler`, `dokumanlar`, `vektor_db` dosyalarının SHA-256'sı göç öncesi/sonrası **aynı**. Gerçek uvicorn'da `GET /api/conversations` iki sohbeti doğru başlık, `2026-12-11T19:28:41Z` (yerel 22:28) ve kapsamla; mesaj durumları `answered`, 4'er kaynak; süreç PID ile kapatıldı.
- **Doğrulama:** 4 yeni API testi (sahte v1 klasörü → API'de doküman, sohbet, kapsam, zaman, durumlar, kaynak bağlama; taşınan sohbette yeni soru + dışa aktarım; tekrar çalıştırma; Chroma yoksa parmak izi adı; gerçek `Veri/vektor_db` salt okunur okunuyor, dosya değişmiyor) + 1 depolama testi. `check.ps1` çıkış 0 (230 test).
- **Commit:** `F4.4: migrate-v1 (v1 sohbetleri ve dokümanları taşındı)`

### 2026-12-12 · F4.3 Arka plan işleme kuyruğu
- **Yapılan:**
  - `services/jobs.py` `IngestionQueue`: tek işçi iş parçacığı, işler geldiği sırayla. `submit()` iş satırı açar (`queued`, doküman kimliği = parmak izi hemen) ve 202 ile döner; işçi `running` → ilerleme ("sayfa X / Y") → `done` (doküman kimliği) ya da `failed` (hata kodu + Türkçe mesaj). `reject()`: işlenmeden reddedilen dosyaya başarısız iş kaydı; çoklu yüklemede her dosyanın bir sonucu olur, bozuk dosya diğerlerini durdurmaz. Açılışta yarıda kalmış işler `JOB_INTERRUPTED` olur (bayt bellekte kaybolduğu için); kapanışta kuyruk durdurulur.
  - `storage/repositories/jobs.py` `JobRepository`; `ingestion_jobs` tablosuna `error_code` sütunu (henüz gerçek `data/` yok, göç gerekmedi).
  - `POST /api/documents` (multipart, çoklu `files`): uzantı .pdf değilse `UNSUPPORTED_FILE`, `max_upload_mb` aşılırsa `FILE_TOO_LARGE` (iş hemen başarısız). `GET /api/jobs` (son 50), `GET /api/jobs/{id}`, `GET /api/jobs/{id}/events` (SSE: `progress`… → `done` + doküman bilgisi ya da `failed` + kod). Akış iş durumunu 0,2 sn aralıkla yokluyor (bilinçli seçim: durum zaten veritabanında, en basit yol); değişmeyen durumda olay yok, 15 sn sessizlikte keep-alive. İş olay şemaları da OpenAPI'de (`event_stream_doc` ortak yardımcısı).
- **Bulunan hata (F1.3 okuyucusu):** PyMuPDF `filetype="pdf"` ipucuna rağmen HTML/düz metni içerikten tanıyıp açıyordu; uzantısı .pdf olan bir web sayfası 1 sayfalık doküman olarak kabul ediliyordu. `load_pdf` artık `document.is_pdf` değilse `PDF_UNREADABLE` veriyor + birim testi. Gerçek PDF'lerde davranış aynı (parça sayıları testleri geçiyor), arama/üretim etkilenmiyor.
- **Doğrulama:** 6 yeni API testi: 5 dosyalık çoklu yükleme (deneme, bozuk, .txt, şifreli, isg) → sonuçlar sırayla `done/failed(PDF_UNREADABLE)/failed(UNSUPPORTED_FILE)/failed(PDF_ENCRYPTED)/done`; işleme sırası gönderim sırası, **aynı anda en fazla 1** iş (ingest sarmalanarak ölçüldü), bitiş zamanları artan; isg akışında ilerleme değerleri artan, son olay `done` + 168 parça. Tekrar yükleme `DOCUMENT_EXISTS` (aynı doküman kimliği); bitmiş işin akışı tek olay; 404; sahte PDF ve büyük dosya; dosyasız istek; yeniden açılışta `JOB_INTERRUPTED`. `check.ps1` çıkış 0 (225 test).
- **Commit:** `F4.3: arka plan yükleme kuyruğu ve ilerleme akışı`

### 2026-12-12 · F4.2 Rotalar + sohbet SSE
- **Yapılan:** PLAN §4.6 uçları (yükleme ve işler F4.3'te, CSV F4.5'te):
  - `GET /api/models`, `POST /api/models/{id}/activate` (önceden yükleme; BİLGE yüklenirken liste `loading` gösterir).
  - `GET/DELETE /api/documents/{id}`, `…/pages`, `…/chunks`, `…/file` (PDF, `inline`, önizleme için). Silinen doküman sohbet kapsamlarından da çıkar (`remove_document_from_scopes`). `DocumentOut.stale`: eski ayarlarla indekslenmiş mi.
  - `POST /api/search` (`services/search.py`): dense / BM25 / hibrit sıraları, skorlar ve süreler; uygulamanın yöntemiyle (ayar `retriever`) modele gidecek kaynaklar; seçili modelin şablonuyla istem önizlemesi (sohbet modelinde mesajlar, BİLGE'de düz metin) ve tahmini token. Model çağrılmaz.
  - Sohbet CRUD + `…/export` (.md, Türkçe dosya adı `filename*`), `POST /api/conversations/{id}/messages` (SSE).
- **SSE tasarımı (`app/api/sse.py`):** `ChatService.ask` senkron üreteç; ayrı iş parçacığında çalışıyor, olaylar asyncio kuyruğuyla akışa geçiyor (olay döngüsü bloklanmıyor). 15 sn olay yoksa `: keep-alive` yorumu. Akış hangi sebeple kapanırsa kapansın `cancel` kuruluyor. Starlette 1.10 kopmayı iki yoldan bildiriyor (ASGI 2.3: görev iptali; 2.4: `send`'de OSError); `EventStreamResponse` ikinci yolda da üreteci açıkça kapatıyor. Akıştan önce denetlenenler (sohbet, model, kapsam) JSON hata olarak dönüyor; akış başladıktan sonrakiler `error` olayı. Her akış sonunda `models.touch()` (BİLGE boşta sayacı).
- **OpenAPI:** SSE olay modelleri (`StatusEventData`, `MetaEventData`, `TokenEventData`, `DoneEventData`, `ErrorEventData`; her birinde `type`) belgeye eklendi (`app/api/openapi.py`); işlem adları fonksiyon adı (17 uç).
- **Aksilik:** FastAPI, özel yanıt sınıfının varsayılan durum kodunu `__init__` imzasından okuyor; `EventStreamResponse`'a `status_code` parametresi eklenince OpenAPI üretimi düzeldi.
- **Doğrulama:** 20 yeni API testi (toplam 28): model listesi/etkinleştirme/hata; doküman listesi, sayfa, 18 parça, PDF baytları, silme + kapsam, 404'ler; arama (3 yöntem, BM25 kök eşleşmesi, kaynak ≤ k, chat/base önizleme, kapsam); sohbet CRUD + doğrulama; SSE olay sırası meta → token×4 → done ve kayıt; BİLGE `status` olayı; model hatası `error` olayı + `error` kaydı; .md dışa aktarım; **istemci kopması iki ASGI yoluyla da** (ham ASGI çağrısı, 5. token'da kopma → cevap `stopped`, sağlayıcı iptali gördü, yarım metin kaydedildi); keep-alive. `check.ps1` çıkış 0.
- **Commit:** `F4.2: rotalar ve sohbet SSE akışı (istemci kopunca durur)`

### 2026-12-12 · F4.1 Uygulama fabrikası, hata işleyici, OpenAPI
- **Başlangıç:** Kullanıcı "Faz 4'e başla" dedi. Yeni bağımlılık yok (FastAPI, uvicorn, httpx, python-multipart F0.5'te kurulmuştu).
- **Yapılan:**
  - `app/services/container.py`: `Services` kabı ve `build_services(settings, embedder=, models=)`. Bütün servisler **tek SQLite motorunu** paylaşıyor; `start()` yarım kalan dokümanları temizliyor (`recover_incomplete`, F1.8 notu) ve eski indeksi günlüğe yazıyor; `close()` llama-server'ı (yalnız kendi başlattığını) durduruyor ve motoru bırakıyor (F2.8/F3.8 notu). `ModelControl` protokolü: API'nin model yöneticisinden beklediği (`statuses`, `touch`, `shutdown_if_idle`, `shutdown`).
  - `build_ingestion_service` isteğe bağlı `sessions` alıyor (CLI ve ölçüm betikleri eskisi gibi kendi motorunu kurar).
  - `app/main.py` `create_app(settings, services_factory=, configure_logs=)`: lifespan (günlük, servisler, BİLGE boşta kapatma zamanlayıcısı `idle_check_seconds` 60 sn, kapanış), CORS (Vite 5173), OpenAPI (işlem adı = fonksiyon adı; frontend tipleri için). Çalıştırma: `uvicorn --factory app.main:create_app`.
  - `app/api/errors.py`: `AppError` → `{code, message, detail}`; doğrulama hatası → `VALIDATION_ERROR` (alan adları `detail`'de); bilinmeyen adres → `NOT_FOUND`; beklenmeyen hata → `INTERNAL_ERROR`, teknik ayrıntı yalnız günlükte.
  - `app/api/middleware.py`: saf ASGI istek günlüğü (`GET /api/health -> 200 (87 ms)`); SSE'yi tamponlamıyor.
  - `GET /api/health`: veritabanı, Ollama, llama-server (running/stopped/missing), doküman sayısı, indeks güncel mi.
  - Yeni hatalar: `UNSUPPORTED_FILE` (415), `FILE_TOO_LARGE` (413), `JOB_NOT_FOUND`, `VALIDATION_ERROR`, `NOT_FOUND`. Ayarlar: `cors_origins`, `max_upload_mb` (100), `idle_check_seconds`.
- **Doğrulama:**
  - `tests/api/` (yeni): sahte embedder + sahte model (`api_support.py`), gerçek SQLite/Chroma. 8 test: `/docs` ve OpenAPI, sağlık (ok / degraded), 404 biçimi, uygulama hatası, beklenmeyen hata (ayrıntı sızmıyor), doğrulama hatası, kapanışta `shutdown`, açılışta yarım doküman temizliği, CORS.
  - Gerçek uvicorn (geçici veri klasörü, gerçek ModelManager): `/docs` 200, `/api/health` → `ollama: true, llama_server: stopped`; süreç PID ile kapatıldı.
  - `check.ps1` çıkış 0 (198 test).
- **Commit:** `F4.1: uygulama fabrikası, hata biçimi, sağlık kontrolü, OpenAPI`

### 2026-12-12 · F3.8 Faz 3 kapanışı
- **Yapılan:**
  - `docs/walkthrough/faz3.md`, Hasan için: ortak LLM arayüzü, Ollama ve BİLGE sağlayıcıları, VRAM politikası, sürümlü şablonlar, "yok" tespiti, sohbet servisi ve olayları, ölçüm ve hakem, iki ders.
  - ILERLEME faz özeti, etiket `v2-faz3`.
- **Kapsam (Q11):** Ollama'sız koşuda `app` **%93** (190 test). Yeni modüllerin çoğu %90–100. İstisna `llm/process.py` %56: gerçek llama-server'ı başlatan kod yalnız `@bilge` testinde çalışıyor. Kapı ≥ %80 ✅.
- **Faz kabul (PLAN §8 Faz 3):**
  - 3 model tek arayüzden çalışıyor; 3B → BİLGE → 8B → 3B geçişinde bellek hatası yok ✅.
  - `rag_chat@v1`, v1 istemini birebir üretiyor ✅.
  - Üretim kapısı: 3B 90/114 (91 ± 2) ✅, yok 6/6 ✅, yanlış "yok" 4 (≤ 5) ✅; 8B 99 (≥ 97) ✅; Q8 0,47 sn ✅; BİLGE 70/114 raporlandı, durmayan 0 ✅.
  - Kapıyı geçmeyen v2 istemleri ve hibrit arama varsayılan yapılmadı (K-20).
- **Faz 4'e not:**
  - API, `ChatService` olaylarını SSE'ye çevirecek; istemci koparsa `stream.close()` ile cevap `stopped` kaydedilir (test edildi).
  - Uygulama yaşam döngüsünde (lifespan) tek SQLite motoru kurulup kapatılmalı; `ModelManager.shutdown_if_idle` için zamanlayıcı ve kapanışta `shutdown` gerekiyor.
  - `GET /api/models`, `ModelManager.statuses()` ile beslenecek.
- **Commit:** `F3.8: Faz 3 kapanışı`

### 2026-12-12 · F3.7 Üretim değerlendirmesi
- **Yapılan:**
  - `eval/runners/generation.py` alt komutları: `run`, `judge`, `calibrate`, `report`. `run` gerçek `ChatService` ile çalışır; devam soruları aynı sohbette sorulur.
  - Otomatik etiketler: "yok", kanıt kaynakta mı, token F1, sayı eşleşmesi, atıflar, ilk token, durma nedeni.
  - `eval/metrics.py`: `token_f1`, `numbers_match`, `cohen_kappa` (ağırlıklı da), testleriyle.
  - 8B hakem 2 istemle sınandı (h1, h2). Ara deneme olarak `rag_chat@v2d` eklendi: kurallar kullanıcı mesajında.
- **Hakem kalibrasyonu** (v1'in elle puanlı 456 cevabı): h1 κ 0,71 (cömert); **h2 κ 0,73, ağırlıklı κ 0,90**, kapı tabanları birebir (3B 91/91, 8B 97/97). h2 seçildi.
- **Sonuç tablosu** (/114 · yok doğru · yanlış yok · ilk token medyan):

  | Yapılandırma | Puan | Yok | Yanlış yok | TTFT | Kapı |
  |---|---|---|---|---|---|
  | 3B v1 dense | 90 | 6/6 | 4 | 469 ms | ✔ |
  | 3B v1 hibrit | 86 | 5/6 | 6 | 453 ms | ✘ |
  | 3B v2a / v2b / v2c hibrit | 103 / 106 / 105 | 2/6 | 0 | ~0,5 sn | ✘ Q6 (uydurma) |
  | 3B v2d hibrit / dense | 99 / 98 | 4/6 / 5/6 | 2 / 1 | ~0,5 sn | ✘ Q6 |
  | 8B v1 hibrit | 99 | 6/6 | 4 | 946 ms | ✔ |
  | BİLGE base@v1 | 70 | 5/6 | 7 | 2.440 ms | Q10 raporlandı; durmayan 0 |
- **Karar (PLAN K-20):**
  - Varsayılan istem `rag_chat@v1` kalır.
  - **Varsayılan arama dense'e döndü (K-18 geri alındı):** hibrit, 3B üretim kapısını geçemedi.
  - v2d → backlog B12. Q8 ✔ (3B ilk token medyanı 0,47 sn).
  - Ayrıntı: `eval/results/F3_uretim.md`.
- **Aksilikler:**
  - BİLGE ısınması sohbet istemi gönderiyordu; düzeltildi.
  - Ollama bir kez 8B yüklerken CUDA hatasıyla çöktü (`0xc0000409`); yeniden denemede geçti.
- **Doğrulama:** `check.ps1` çıkış 0.
- **Commit:** `F3.7: üretim ölçümü, 8B hakem kalibrasyonu, kapı kararı (K-20)`

### 2026-12-12 · F3.6 Sohbet servisi (uçtan uca akış + ölçüm)
- **Yapılan:**
  - `storage/repositories/conversations.py` `ConversationRepository`: sohbet oluştur/getir/listele (`all`)/güncelle/sil; mesaj ekle (ilk sorudan en fazla 60 karakterlik başlık); `history(turns)` (yalnız answered/not_found cevaplar; yarım ve hatalı cevap modele geri verilmez); `user_questions`; sorgu kaydı ekle/oku. Sohbet silinince mesajlar CASCADE ile gider, sorgu kayıtları (araştırma verisi) kalır.
  - `core/errors.py`: `ConversationNotFoundError` (404).
  - `core/config.py`: `prompt_chat` (`rag_chat@v1`), `prompt_base` (`rag_base@v1`), `prompt_general_chat`, `prompt_general_base`, `answer_max_tokens` 512, `temperature` 0,0.
  - `services/chat.py` `ChatService.ask(ChatRequest, cancel)`: PLAN §4.7 akışı (geçmiş, devam sorusu arama metni, kapsamlı arama, şablon seçimi, `ModelManager.ensure_ready`, akış, son işlem, mesaj ve `query_logs`). Olaylar: `MetaEvent` → (`StatusEvent`) → `TokenOut`… → `DoneOut` ya da `ErrorOut`. Model hazırlığı ayrı iş parçacığında çalışır, böylece "BİLGE yükleniyor…" yükleme sürerken akışa düşer. İptal iki yolla olur: `cancel` olayı ya da istemcinin akışı kapatması (GeneratorExit). İkisinde de yarım cevap `stopped` kaydedilir. Hata yolunda mesaj `error` kaydedilir ve `error_code` yazılır.
  - Ölçümler: `retrieval_ms`, `ttft_ms` (sorudan ilk token'a, kullanıcının beklediği), `llm_ttft_ms` (yalnız model), `generation_ms`, `total_ms`, token'lar, `stop_reason`, `index_version`.
- **Doğrulama:**
  - 10 bütünleşme testi, sahte model ile; SQLite, Chroma, hibrit arama ve şablonlar gerçek. Kapsanan durumlar: RAG akışı, geçmiş + devam sorusu, kapsamsız genel sohbet, kapsam güncelleme + BİLGE (durum olayı, completion istemi, stop dizgileri), iptal, istemci kopması, sağlayıcı hatası, model başlatma hatası, olmayan sohbet, silmede sorgu kaydının kalması.
  - `check.ps1` çıkış 0 (181 test).
- **Gerçek donanım duman testi** (3B, isg PDF, geçici data/):
  - "Risk ne demektir?" ve "İş kazası nasıl tanımlanır?" doğru cevaplandı.
  - İlk token: soğuk başlangıçta 3,1 sn (model yükleme); ısınınca 0,42–0,56 sn, Q8 sınırı (≤ 1,0 sn) içinde.
  - Arama 42–86 ms.
  - "Ev hizmetleri" sorusu bilinen arama kaçırması (F2: 2. soru): "yok" cevabı geldi, durum `not_found`.
  - Devam sorusu ("Peki askeri işyerlerine?") arama metnine birleşti.
- **Commit:** `F3.6: sohbet servisi (uçtan uca akış, iptal, ölçüm kaydı)`

### 2026-12-12 · F3.5 Son işlem: "yok" tespiti, atıflar, cevap durumu
- **Yapılan:** `app/rag/generation/postprocess.py`. **"Yok" tespiti:** metin normalize edilir (Türkçe küçük harf, `* _ \` # >` atılır, boşluk teke), kalıplar v1'in üç kalıbını kapsar ve başka söyleyişleri de tanır: doküman/kaynak/parça/metin + 0–4 kelime + yok / bulunmuyor / yer almamaktadır / geçmiyor / belirtilmemiş …, ayrıca "cevaplanmamış" (BİLGE). Olumsuz ekler açıkça yazıldı ("belirtilmiş" olumlu ≠ "belirtilmemiş"). Yalnızca **ilk cümleye** bakılır. **Çekince kuralı:** "yok"tan sonra ilk iki cümlede ancak/fakat/ama/yine de gelirse cevap bilgi veriyor demektir ve "cevaplandı" sayılır. **Atıflar:** `[1]`, `[1][3]`, `[1, 3]`, `[1-3]`; kaynak sayısı dışındaki numara geçersiz listesine gider. **Durum** önceliği: error > stopped > not_found > answered; boş cevap not_found.
- **v1 cevaplarıyla karşılaştırma:** v1'in 18 ölçüm dosyasındaki 1.134 cevapta v1 alt dizgi yöntemiyle 12 fark çıktı; hepsi elle incelendi ve yeni yöntemin lehine. 7'sinde model "Dokümanda bilgi yok." ya da "geçmediği için bilmediğim bir bilgi" yazmış, v1 kaçırmış (3B #46×3, #62×2, k6 #53, #54). 4'ünde cevap önce verilmiş, sona çelişkili bir "yok" eklenmiş (3B #26×3, #58); yeni yöntem bunlara "cevaplandı" diyor. 1'i çekinceli doğru cevap (8B #7: "yok. Ancak … yansıtamaz").
- **Doğrulama:** 23 birim testi (13 olumlu, 8 olumsuz örnek, atıflar, durumlar). `check.ps1` çıkış 0 (171 test).
- **Karar:** Değerlendirmede (F3.7) "yok" etiketi bu fonksiyonla verilir. v1 sayılarıyla kıyaslarken bu 12'lik fark not edilir.
- **Commit:** `F3.5: cevap son işlemi (yok tespiti, atıflar, durum)`

### 2026-12-12 · F3.4 İstem şablonları ve bağlam kurucu
- **Yapılan:** `app/rag/prompting/`: 7 şablon dosyası `templates/<id>@<sürüm>.md` (ön bilgi + `## system`/`## user` ya da `## prompt` bölümleri): `rag_chat@v1` (v1 birebir), `rag_chat@v2a/v2b/v2c` (numaralı kaynaklar `<kaynaklar>` içinde; v2b atıf kuralı, v2c 6 kural), `rag_base@v1` (F0.6 Şablon B, stop `\n\n`, `\n[`, `###`; 160 token), `general_chat@v1`, `general_base@v1`. `templates.py` yükleyici (dosya adı = `id@sürüm` denetimi, bölüm denetimi, `###` alt başlıkları bölüm sayılmaz). `context.py`: iki kaynak biçimi (`v1`: `[Sayfa N]`, `numbered`: `[n] dosya · sayfa p`), token tahmini uzunluk/2,5 (Ministral Türkçede ölçülen ~2,95 karakter/token; güvenli taraf), bütçe aşılınca en alttaki kaynaklar düşer, ilk kaynak her zaman girer. `builder.py`: chat → sistem + geçmiş + kullanıcı (v1 düzeni); base → tek metin, geçmiş yok; bütçe = num_ctx − 512 cevap payı − şablon/soru/geçmiş; `BuiltPrompt.params()` şablonun stop/max_tokens değerlerini genel ayarların üstüne yazar.
- **Doğrulama:** 13 birim testi; `rag_chat@v1` çıktısı v1 `rag_mesajlari` ile geçmişli ve geçmişsiz **birebir aynı** (anlık görüntü). Uzun bağlamda kırpma 4096 − 512 sınırında. `check.ps1` çıkış 0 (148 test).
- **Karar:** Şablon metinleri kodda değil dosyada (PLAN §5.2); sürüm adı (`rag_chat@v2a`) ölçüm kaydına yazılacak.
- **Commit:** `F3.4: istem şablonları ve bağlam kurucu`

### 2026-12-12 · F3.3 Model yöneticisi
- **Yapılan:** `app/llm/registry.py`: 3 model (`ministral-3b` varsayılan, `ministral-8b`, `bilge-9b`; aile chat/base; BİLGE notu "Bilge ile geliştirilmiştir · lisans bağlantısı"). `app/llm/manager.py` `ModelManager`: `statuses()` (ready/loading/offline/missing + `loaded` + Türkçe ayrıntı, ör. "ollama pull …", ".env'de yol yok"); `ensure_ready(id, on_status)` VRAM politikasıyla: **V1** Ollama modelleri arası geçişte diğeri boşaltılır, **V2** BİLGE öncesi Ollama sohbet modelleri boşaltılır + "BİLGE yükleniyor…" bildirimi + llama-server başlat/bekle, **V3** Ollama'ya dönünce llama-server durur, **V4** embedding'e dokunulmaz. `shutdown_if_idle()` (15 dk), `touch()`, `shutdown()` (yalnız kendi süreci). Kilitle iş parçacığı güvenli.
- **Kabul (gerçek donanım, `@ollama @bilge`):** 3B → BİLGE → 8B → 3B, her adımda gerçek cevap ("Ankara"), bellek hatası yok. VRAM: 3B 3.729 MiB · BİLGE 5.513 · 8B 4.445 · 3B 3.729 (sınır 6.141). İlk cevap (yükleme dahil): 3B 6,6 sn · BİLGE 0,14 sn (hazır olduktan sonra) · 8B 11,6 sn. Test sonrası VRAM boş, 8081'de süreç yok.
- **Doğrulama:** 7 birim testi (durumlar, Ollama kapalı / BİLGE yolu yok, V1/V2/V3, kurulu olmayan model mesajı, BİLGE başlamazsa temiz durum, boşta kapatma saatle). `check.ps1` çıkış 0.
- **Commit:** `F3.3: model yöneticisi (3 model, VRAM politikası, boşta kapatma)`

### 2026-12-12 · F3.2 llama.cpp sağlayıcısı + llama-server süreci
- **Yapılan:** `app/llm/llamacpp_provider.py`: `/completion` SSE akışı (`data: {...}` satırları), yalnız `CompletionPrompt` (Base model; sohbet istemi `ProviderError`), varsayılan `n_predict` 160, `cache_prompt`, stop/seed/top_p/repeat_penalty; `stop_type` → stop/length; iptal (bağlantı kapanır → sunucu üretimi keser); token sayıları `timings`'ten. `app/llm/process.py`: `LlamaServerConfig` (F0.6 bayrakları `-c 4096 -np 1 -ngl 99 -fa on --no-webui`, 127.0.0.1), `LlamaServerProcess.start/wait_ready/stop/is_running` (pencere açmadan, çıktı `data/logs/llama-server.log`'a; port doluysa başlatmaz; yalnız kendi sürecini kapatır). `find_cuda_bin_dirs`: ayar → `CUDA_PATH` → **makine ortamı (kayıt defteri)**: bu oturumun süreci `CUDA_PATH`'i görmüyordu, F0.6 bulgusu yeniden doğrulandı. Çökme teşhisi: çıkış kodu, `0xC0000135` için CUDA ipucu, günlüğün son 15 satırı. Yeni hatalar `ModelStartError` (`MODEL_START_FAILED`), `ModelUnavailableError`. Ayarlar: `llama_server_ctx/gpu_layers/start_timeout`, `bilge_idle_minutes` (15).
- **Doğrulama:** 8 birim testi (sahte HTTP: akış + istek gövdesi, sınır → length, iptal, sohbet istemi reddi, sunucu/bağlantı hatası; CUDA klasörleri ve PATH, komut bayrakları, eksik dosya, DLL hatası açıklaması). **`@bilge`:** gerçek llama-server başladı, "Ankara" cevabı, durdu (10,7 sn toplam); VRAM 261 MiB'a döndü, 8081'de süreç kalmadı. `check.ps1` çıkış 0.
- **Commit:** `F3.2: BİLGE için llama.cpp sağlayıcısı ve sunucu süreci`

### 2026-12-12 · F3.1 LLM arayüzü + Ollama sağlayıcısı
- **Başlangıç:** Kullanıcı "Faz 3'e başla" dedi. Faz kurulumu: kökte `.env`, `.env.example`'dan oluşturuldu (BİLGE yolları; git dışı). F0.6 Şablon B'nin tam metni yalnız oturum scratchpad'indeki spike betiğindeydi; F3.4'te kalıcı şablon dosyasına taşınacak.
- **Yapılan:** `app/llm/base.py`: `ChatPrompt` (mesajlar) / `CompletionPrompt` (düz metin, Base model), `GenerationParams` (temperature, max_tokens, stop, seed, top_p, repeat_penalty), `Usage` (prompt/completion token, **ttft_ms**, total_ms, stop_reason), olaylar `TokenEvent`/`DoneEvent`, `LLMProvider` protokolü, `collect()`. `app/llm/ollama_provider.py`: `client.chat`/`generate(raw=True)` akışla; iptal (`threading.Event` ya da üreteci kapatma → bağlantı kapanır, `stop_reason="cancelled"`); token sayıları Ollama'nın son parçasından; `keep_alive` (varsayılan 30 dk); `unload()` (keep_alive=0, VRAM V2), `is_loaded()` (`ps`); `list_ollama_models`, `model_installed` ("ad" = "ad:latest").
- **Doğrulama:** 6 birim testi (sahte istemci: akış/kullanım, completion ham istem ve seçenekler, iptal, üreteci kapatma, hata eşlemesi, model listesi) + `@ollama`: gerçek 3B "Ankara" cevabı ve token/ttft ölçümü, 5. tokende iptal, `unload` sonrası bellekte değil. `check.ps1` çıkış 0.
- **Commit:** `F3.1: LLM arayüzü ve Ollama sağlayıcısı (akış, iptal, ölçüm)`

### 2026-12-12 · F2.8 Faz 2 kapanışı
- **Yapılan:** `docs/walkthrough/faz2.md` (Hasan için: ölçüm verisi, Recall/MRR, arama yöntemleri, eşdeğerlik, deneyler ve aşırı uyum kontrolü, reindex, devam soruları, jüri soruları). Kapsam ölçümü. ILERLEME faz özeti, etiket `v2-faz2`.
- **Kapsam (Q11):** Ollama'sız varsayılan koşuda `app` **%96** (918 satır); `ollama` testleriyle birlikte `app` + `eval` %94. Kapı ≥ %80 ✅.
- **Faz kabul (PLAN §8 Faz 2):** v1 eşdeğerliği kanıtlandı (63/63 soru aynı) ✅; seçilen yapılandırma Q1 (R@4 0,96 ≥ 0,95) ✅ ve Q2 (R@1 0,72 ≥ 0,72) ✅; devam setinde ≥ v1 (arama düzeyi 10/10) ✅; 2. ve 43. sorular raporlandı (43 hibritle çözüldü, 2 tek satırlık bent: açık) ✅. `check.ps1` yeşil.
- **Bilinen küçük not:** Testler her serviste yeni bir SQLite motoru kuruyor ve kapatmıyor → `ResourceWarning` (yalnız testlerde; uygulamada motor tek). F4'te uygulama yaşam döngüsüne (lifespan) motoru kapatma eklenecek.
- **Faz 3'e not:** Yapı farkındalıklı parçalama (B10) üretim ölçümünde aday; devam soruları cevap düzeyinde (v1 8/10) Faz 3'te ölçülecek; ölçüm betiklerindeki arama hattı Faz 3'ün sohbet servisine taşınınca tek kod yolu korunacak.
- **Commit:** `F2.8: Faz 2 kapanışı`

### 2026-12-12 · F2.7 Devam soruları
- **Yapılan:** `app/rag/query/followup.py`: kural değer nesnesi `FollowupRule` (bağlantı kelimeleri, "kısa soru" eşiği, n). `V1_RULE` (birebir), `V2A_RULE` (+ ek bağlantı kelimeleri: ya, hani, onunla, bunlara…), `V2_RULE` (v2a + "≤ 3 kelimelik soru devamdır"). Türkçe küçük harf: v1'in `lower()`'ı "İkincisi"ni kaçırıyordu, düzeltildi (63'lük sette etkisi yok). Ayar `followup_rule` (varsayılan v1). Retrieval betiğine `--followup` eklendi.
- **Veri:** `eval/datasets/devam_seti.csv` kopyasına `dokuman` + `kanit` sütunları eklendi (11 kanıt, PDF metninde birebir doğrulandı). Asıl `Veri/devam_test_seti.csv` değişmedi.
- **Ölçüm** (`eval/runners/followup.py`, arama düzeyi, @4): v1+dense 9/10 · **v1+hibrit 10/10**, kontrol ihlali 0/2 · v2a+hibrit 10/10 (fark yok) · v2: 1/2 kontrol ihlali (7.1 "Embedding nedir?" konu değişimi birleşti, kanıt kayboldu). 63'lük sette v2a/v2 = v1. Ayrıntı: `eval/results/F2_deneyler.md` (F2.7 bölümü).
- **Karar:** PLAN **K-19**: devam kuralı v1 kalır (K-15 doğrulandı), "kısa soru" kuralı reddedildi; v2a kodda aday. Devam sorularındaki kazanç hibrit aramadan geldi.
- **Doğrulama:** 3 yeni birim testi (v2a kelimeleri, kısa soru kuralının konu değişimini birleştirmesi, İ harfi) + `@ollama` regresyon testi (10/10, 0/2). `check.ps1` çıkış 0, 114 passed (6 `ollama` testi ayrı); `-m ollama` 6 passed.
- **Commit:** `F2.7: devam soruları ölçümü (v1 kural + hibrit 10/10)`

### 2026-12-12 · F2.6 v2 arama yapılandırması + reindex
- **Yapılan:** Varsayılanlar K-18'e göre: `retriever=hybrid`, `bm25_stem=5`, `hybrid_candidates=10`, `rrf_k=60` (v1 için `ADA_RETRIEVER=dense`). Arama yöntemi `index_version`'a girmiyor (indeks değişmez). `IngestionService.stale_documents()`, `index_is_current()` artık dokümanların kendi sürümünden hesaplanıyor (boş kütüphane güncel). `reindex()`: yalnız eskimiş dokümanları yükleme sırasıyla, saklanan PDF'ten yeniden işler; hata olursa o dokümanın vektörleri silinir ve sürümü boşaltılır, yeniden çalıştırınca kaldığı yerden devam eder; bitince `meta.index_version` yazılır. `app/cli.py`: `python -m app.cli status` (çıkış 0 güncel / 2 eski) ve `reindex` (çıkış 1 + Türkçe mesaj hata durumunda). Eval CSV'leri LF satır sonuyla yazılıyor (git uyarıları bitti).
- **Kabul:** Geçici klasörde gerçek Ollama ile: deneme yüklendi → `status` güncel; `ADA_CHUNK_SIZE=300` → `status` "ESKİ", çıkış 2 → `reindex` 18 → 30 parça → `status` güncel.
- **Doğrulama:** 4 yeni bütünleşme testi (parçalama değişince yeniden indeksleme; Ollama ortada kapanınca yarım vektör kalmaması ve devam; arama yönteminin indeksi etkilememesi; CLI çıkış kodları). v1 eşdeğerlik testi `--retriever dense` ile sabitlendi; yeni `@ollama` testi v2 varsayılanlarının sonucunu (R@4 0,96, R@8 1,00, bulunamayan 2 ve 57) sabitliyor. `check.ps1` çıkış 0, 111 passed; `-m ollama` 5 passed.
- **Commit:** `F2.6: v2 arama yapılandırması (hibrit) + reindex komutu`

### 2026-12-12 · F2.5 Arama deneyleri
- **Yapılan (kod):** Parçalayıcı ön ayarları `recursive` (v1), `sentence`, `structure` (fıkra/bent); v1 adı ve `index_version` değişmedi. `rag/retrieval/`: `lexical.py` (BM25, ek paket yok; Türkçe küçük harf İ/I; isteğe bağlı kök kırpma), `hybrid.py` (RRF), `mmr.py`, `factory.py` (`build_retriever(settings, store, embedder)`: uygulama ve ölçüm aynı fabrikayı kullanır). `VectorStore.all_chunks()` ve `get_embeddings()`. Ayarlar: `chunker`, `retriever`, `hybrid_candidates`, `rrf_k`, `bm25_stem`, `mmr_lambda` (varsayılanlar v1 davranışı). Betiğe karşılık gelen seçenekler eklendi.
- **Deneyler:** 24 koşu; tablo ve bulgular `eval/results/F2_deneyler.md`. Kısaca: (a) embeddinggemma görev önekleri R@1'i 0,72 → 0,67 düşürdü ✗; (b) cümle/yapı parçalama R@1'i 0,79'a kadar çıkarıp R@2/@4'ü düşürdü ✗ (backlog B10); temizlik `basic` ✗; (c) BM25 tek başına zayıf (R@4 0,82), **hibrit + 5 harf kök** taban ile eşit ya da üstünde; (d) MMR ✗; (e) güvenli skor eşiği yok ("yok" soruları 0,41–0,60; cevaplıların 26/57'si < 0,60), k=4 kalıyor (v1 üretim: k2 85, k4 91, k6 86); (f) pymupdf4llm denenmedi: test PDF'lerinde tablo yok, yeni bağımlılık (backlog B11).
- **Kazanan:** `e3_hibrit_kok5_n10`: R@1 0,72 · R@2 0,91 · **R@4 0,96** · R@8 **1,00** · MRR **0,835** (taban 0,72 / 0,91 / 0,95 / 0,98 / 0,830). Duyarlılık: aday 8/12/15/20 → R@4 0,95–0,96, MRR 0,830–0,835 (kararlı plato). Kök 4 ya da 6 R@1'i düşürüyor. Devam @4 0,86 → 1,00 (43. soru çözüldü). Kalan: 2 ve 57.
- **Karar:** PLAN §11 **K-18** (v2 arama yapılandırması). Backlog B10 (yapı parçalama, üretimde ölç), B11 (pymupdf4llm).
- **Doğrulama:** 14 yeni birim testi (Türkçe küçük harf, kök kırpma, BM25 sıralaması ve kapsam, RRF ve eşitlik, hibrit, MMR tekrar bastırma, fabrika, parçalayıcı ön ayarları). v1 eşdeğerlik testi yeni kodla yine geçiyor. `check.ps1` çıkış 0, 107 passed.
- **Commit:** `F2.5: arama deneyleri (hibrit BM25+RRF kazandı, R@4 0,96)`

### 2026-12-12 · F2.4 v1 eşdeğerliği kapısı ✅
- **Ölçüm:** `python -m eval.runners.retrieval --label v2_esdeger --compare eval/results/v1/olcumler/baseline.csv` → 186 parça; Recall@1/2/4/6/8 = **0,72 / 0,91 / 0,95 / 0,96 / 0,98** (v1 ile aynı), MRR **0,830** (yeni ölçüt; v2 başlangıç değeri). Kategori @4: basit 0,97, sayı 1,00, çoklu 0,86, devam 0,86.
- **Soru soru:** arama metni **63/63**, kanıt sıraları **63/63** v1 ile aynı. Kapı (0,95 ± 0,02) geçti; fark sıfır.
- **@4'te bulunamayan 3 soru (PLAN "2. ve 43. sorular"):** **2** (basit, "ev hizmetlerine uygulanır mı?"): kanıt "c) Ev hizmetleri." tek satırlık liste maddesi, ilk 8'de yok; anlamsal arama kısa maddeyi kaçırıyor → sözcük araması (BM25) adayı. **43** (devam, "Bunların hakları kısıtlanabilir mi?"): kanıt 6. sırada. **57** (çoklu, embedding + vektör DB): iki kanıttan biri 7. sırada.
- **Kalıcı kanıt:** `tests/integration/test_v1_parity.py` (`@ollama`): sayıları ve bulunamayan soruları sabitler; arama hattındaki istenmeyen değişikliği yakalar. Koşu kaydı `eval/results/runs/v2_esdeger.csv` + `experiments.csv` ilk satırı.
- **Commit:** `F2.4: v1 eşdeğerliği kanıtlandı (Recall@4 0,95; 63/63 soru aynı)`

### 2026-12-12 · F2.3 Arama ölçüm betiği
- **Yapılan:** `eval/` artık bir Python paketi. `eval/metrics.py`: kanıt sırası, Recall@k, MRR (saf fonksiyonlar, v1 `olcum.py` tanımlarıyla aynı). `eval/common.py`: 63'lük seti okuma, **geçici klasörde uygulamanın kendi yükleme servisiyle kütüphane kurma**, Excel uyumlu CSV (`;`, UTF-8 BOM, ondalık virgül), `experiments.csv`'ye satır ekleme (yeni sütunda başlık genişler), git commit'i. `eval/runners/retrieval.py`: komut satırı (parça boyutu/örtüşme, temizlik, önekler, arama yöntemi, `--compare` ile v1 koşusuyla soru soru karşılaştırma, `--no-save`).
- **Sapma (gerekçeli):** v1 ölçümü devam sorularında arama metnini v1 birleştirmesiyle kuruyordu. Eşdeğerlik için bu fonksiyon F2.7'yi beklemeden `app/rag/query/followup.py`'ye **birebir** taşındı (`is_followup`, `build_search_query`). F2.7 bunu genişletecek.
- **Araçlar:** `eval/` lint (ruff, backend ayarlarıyla), tip kontrolü (mypy strict, `mypy_path=".."`) ve testlere (pytest `pythonpath=[".."]`) dahil edildi; `check.ps1` güncellendi. `eval/README.md`'ye kullanım ve tanımlar eklendi.
- **Doğrulama:** 13 yeni birim testi (ölçütler, boşluk normalleştirme, yanlış doküman eşleşmesi, çoklu kanıt, devam birleştirme, CSV başlık genişlemesi, 63/57 soru sayısı). Kaydetmeden deneme koşusu: 186 parça, 8,2 sn. `check.ps1` çıkış 0, 93 passed.
- **Commit:** `F2.3: arama ölçüm betiği (Recall@k, MRR, v1 karşılaştırma)`

### 2026-12-12 · F2.2 Arama katmanı
- **Yapılan:** `app/rag/retrieval/`: `Retriever` protokolü (`name`, `retrieve(query, k, document_ids)`; `None` = bütün kütüphane, boş liste = sonuç yok), `VectorIndex` protokolü (aramanın vektör deposundan beklediği tek metot), `DenseRetriever` (v1 `similarity_search` eşdeğeri). `StoredChunk` `storage/`'dan `rag/types.py`'ye taşındı, `ScoredChunk` eklendi: artık depolama `rag`'ın tiplerine bağlı, `rag` depolamaya bağlı değil. `VectorStore.document_ids()` eklendi (F2.5 sözcük araması için).
- **Ölçüm → karar:** embeddinggemma vektörleri birim uzunlukta (|v| = 1,0000). Chroma'nın l2 (kare) mesafesi kesin olarak kosinüs benzerliğine çevriliyor: `cos = 1 − d/2`. Skor "büyük = iyi" ve arayüzde gösterilebilir.
- **Doğrulama:** 8 birim testi (sıra, skor çevirisi l2/cosine/ip, kapsam iletimi, boş kapsam, geçersiz mesafe) + 1 bütünleşme testi (gerçek Chroma: parçanın kendi metniyle arayınca en üstte, skor 1,0; kapsam süzgeci). `check.ps1` çıkış 0, 80 passed.
- **Commit:** `F2.2: arama katmanı (Retriever arayüzü, yoğun arama)`

### 2026-12-12 · F2.1 Veri setleri ve v1 sonuçları
- **Yapılan:** Kullanıcı "ne gerekiyorsa sen yap ve Faz 2'ye başla" dedi. `Veri/` → `eval/datasets/` **kopyalandı** (asıllar F9'a kadar yerinde): `test_seti_63.csv` (← `test_seti_v2.csv`), `test_seti_18.csv`, `devam_seti.csv`, `documents/` (deneme, isg), `edge_cases/` (4 PDF). v1 ölçüm çıktıları `eval/results/v1/`'e (`deneyler.csv`, `olcumler/*.csv`, `sonuclar*.csv`, `devam_sonuclari*.csv`). İki README (sütunlar, kategori sayıları, sınırlılık). `tests/conftest.py` artık `eval/datasets/`'i kullanıyor.
- **Not:** Kullanım kayıtları (`Veri/kayit*.csv`) ölçüm sonucu olmadığı için kopyalanmadı.
- **Doğrulama:** Kopyalar bayt bayt aynı (`cmp`). `check.ps1` çıkış 0, 71 passed; `pytest -m ollama` 3 passed (yeni yoldan).
- **Commit:** `F2.1: veri setleri ve v1 sonuçları eval/'e kopyalandı`

### 2026-12-12 · F1.8 Faz 1 kapanışı
- **Yapılan:** `docs/walkthrough/faz1.md` (Hasan için: katmanlar, ayarlar, hatalar, ingestion, depolama, embedding, servis ve geri alma, testler, jüri soruları). ILERLEME faz özeti güncellendi, etiket `v2-faz1`.
- **Faz kabul (PLAN §8 Faz 1):** parça sayıları v1 ile aynı (18 / 168 / 672) ✅; Q9: 112 sayfa 14,4 sn ≤ 25 ✅; testler gerçek `data/`'ya dokunmuyor (otomatik fikstür) ✅; `check.ps1` yeşil (71 passed + 3 `ollama` elle geçti) ✅. Ek: embedding vektörleri v1 ile birebir aynı.
- **Faz 2'ye not:** chromadb'nin "legacy embedding function config" uyarısı zararsız, izlenecek. F2.6'da `index_is_current()` + `reindex` komutu bağlanacak. `recover_incomplete()` F4'te uygulama açılışına bağlanacak.
- **Commit:** `F1.8: Faz 1 kapanışı`

### 2026-12-12 · F1.7 Uç durum testleri
- **Yapılan:** `tests/integration/test_edge_cases.py`: bozuk → `PDF_UNREADABLE`, şifreli → `PDF_ENCRYPTED`, taranmış → `PDF_NO_TEXT` (hepsi 422, iz yok); aynı gönderide bozuk + deneme + şifreli → deneme yine yükleniyor (v1'de bozuk dosya diğerlerini durduruyordu); **Ollama kapalı** (gerçek istemci, kapalı port) → `OLLAMA_UNAVAILABLE`, iz yok. `@ollama`: gerçek embedding ile deneme yükle + kapsamlı arama; 112 sayfa süresi.
- **Q9 ölçümü:** `uzun_112_sayfa.pdf` → 112 sayfa / **672 parça**, 3 koşu: 14,7 / 14,4 / 14,2 sn (medyan **14,4 sn**; v1 19,9 sn, kabul ≤ 25, hedef ≤ 20). Model önceden ısıtıldı; ölçüm yalnız işleme süresi. v1'de bu dosya tek istekte Ollama'yı çökertiyordu; 32'lik paketlerle sorun yok.
- **Doğrulama:** `check.ps1` çıkış 0, 71 passed (3 `ollama` testi varsayılan koşuda seçilmiyor; elle koşuldu, geçti).
- **Sapma:** ILERLEME güncellemesi betik hatası yüzünden `F1.7` commit'ine girmedi; geçmiş yeniden yazılmadığı için ayrı commit'le eklendi.
- **Commit:** `F1.7: uç durum testleri (112 sayfa 14,4 sn)` + `F1.7: ILERLEME kaydı`

### 2026-12-12 · F1.6 Yükleme servisi
- **Yapılan:** `app/services/ingestion.py`: `IngestionService.ingest(data, filename, progress)`: parmak izi → hazırsa `DocumentExistsError`; oku → temizle → parçala (buraya kadar hiçbir şey yazılmaz; 0 parça → `PdfNoTextError`); "processing" satırı → 32'lik paketlerle embed + Chroma, her pakette `progress(oran, "sayfa X / Y")` → PDF dosyası → "ready" + sayılar + `index_version`. 3.–4. adımda **her** hata (iptal dahil, `BaseException`) vektör + dosya + satırı geri alır. Ayrıca `list_documents`, `get`, `delete`, `get_chunks`, `get_pages` (ham sayfa metni, v1 gibi), `index_is_current`, `recover_incomplete` (başlangıçta yarım kalanları temizler), `build_ingestion_service(settings, embedder=None)`. `compute_index_version` = SHA-256(parçalayıcı adı + embedder adı + clean_mode)[:12]; kütüphanenin sürümü `meta`'da.
- **Karar:** Metinsiz (taranmış) PDF kütüphaneye `no_text` satırı olarak eklenmiyor; hata verip iz bırakmıyor (v1'de de eklenmiyordu). `no_text` durumu şemada kalıyor, kullanılmıyor.
- **Karar:** Önceki denemeden "processing" kalmış aynı doküman yeniden yüklenince hata değil, artıklar temizlenip yeniden işleniyor.
- **Doğrulama:** 9 yeni bütünleşme testi (sahte embedder): deneme → 4 sayfa / 18 parça, ilerleme artan, 0 → 1; tekrar yükleme reddi; **embedding 3. pakette çökünce** ve **dosya kaydı çökünce** satır, vektör, dosya ve `meta` boş; taranmış PDF iz bırakmıyor; yarım kalan yeniden yüklenebiliyor ve başlangıçta temizleniyor; silme/okuma; ayar değişince `index_version` değişiyor. `check.ps1` çıkış 0, 66 passed.
- **Commit:** `F1.6: yükleme servisi (tekilleştirme, ilerleme, geri alma)`

### 2026-12-12 · F1.5 Embedding
- **Yapılan:** `app/rag/embedding/`: `Embedder` protokolü (`name`, `embed_documents`, `embed_query`); `OllamaEmbedder` (`ollama.Client.embed` doğrudan; `batch_size`'lık paketler; sorgu/doküman önekleri varsayılan boş; `num_gpu=0` ile CPU modu (V4); hatalar `map_ollama_error` ile Türkçe hatalara; eksik vektör gelirse sağlayıcı hatası). `build_embedder(settings)` tek kurulum noktası.
- **v1 eşdeğerliği:** Aynı metinler v1'in `langchain_ollama.OllamaEmbeddings`'i ve v2 ile gömüldü: 768 boyut, en büyük fark **0,0** (doküman ve sorgu). Yani v1'in Chroma'daki vektörleriyle uyumlu.
- **Doğrulama:** 9 birim testi (sahte istemci: paketleme ve sıra, boş liste, önekler, CPU seçeneği, bağlantı/model eksik/eksik vektör hataları, ayarlardan kurulum) + 1 `@ollama` testi gerçek Ollama ile geçti. `check.ps1` çıkış 0, 57 passed (1 `ollama` testi varsayılan olarak seçilmiyor).
- **Commit:** `F1.5: Ollama embedding istemcisi (v1 ile aynı vektörler)`

### 2026-12-12 · F1.4 Depolama katmanı
- **Yapılan:** `app/storage/db.py` (SQLAlchemy 2 motoru; SQLite'ta `foreign_keys=ON` ve WAL; `init_db` şemayı kurar ve `meta.schema_version=1` yazar). `models.py`: `documents`, `ingestion_jobs`, `conversations` (kapsam JSON), `messages` (sohbet silinince mesajlar da silinir), `query_logs`, `meta`. `repositories/documents.py` (`DocumentInfo` değer nesnesi; her işlem kendi oturumunda), `repositories/meta.py`. `file_store.py`: PDF'ler `data/documents/<id>.pdf`; kimlik `[0-9a-f]{16}` dışındaysa reddedilir (yol geçişi engeli). `vector_store.py`: chromadb doğrudan, koleksiyon `library`, mesafe ayarla açıkça (`l2`), telemetri kapalı, embedding'i biz veriyoruz (`embedding_function=None`); parça kimliği v1 biçiminde `<id>_<no>`; kapsam süzgeci `$in`, boş kapsam → boş sonuç.
- **Kontrol:** v1'in Chroma koleksiyonu da `l2` mesafesiyle kurulmuş (168 parça). v2 aynı mesafeyle başlıyor; değişiklik F2 değerlendirme kapısından geçerse yapılır.
- **Not:** chromadb kendi içinden "legacy embedding function config" DeprecationWarning'i veriyor (bizim kodumuz değil, işlevi etkilemiyor).
- **Doğrulama:** 13 yeni bütünleşme testi (şema + `schema_version`, doküman deposu CRUD/süzgeç, sohbet silinince mesajların silinmesi, dosya deposu ve yol geçişi reddi, vektör ekle/ara/süz/sil, kapatıp yeniden açınca kalıcılık). `check.ps1` çıkış 0, 48 passed.
- **Commit:** `F1.4: depolama katmanı (SQLite, dosya deposu, Chroma)`

### 2026-12-12 · F1.3 Doküman işleme birimleri
- **Yapılan:** `app/rag/types.py` (`Page`, `Chunk`); `app/rag/ingestion/`: `loader.load_pdf` (bozuk → `PdfUnreadableError`, parolalı → `PdfEncryptedError`, metinsiz → boş sayfalar), `cleaner` (`none` = v1 birebir, varsayılan; `basic` = NFC + tire birleştirme + boşluk/boş satır sadeleştirme), `chunker` (`Chunker` protokolü + `RecursiveChunker`: sayfa sayfa, index 1'den, `name="recursive-500-50"`), `fingerprint` (SHA-256[:16]).
- **v1 eşdeğerliği:** deneme.pdf → 4 sayfa / **18 parça**, isg_kanunu_6331.pdf → 28 sayfa / **168 parça** (v1 ile aynı). Parmak izi v1 formülüyle aynı.
- **Karar:** PyMuPDF'in yarım tip bilgisi mypy strict'i bozuyordu → `pyproject.toml`'da `follow_imports="skip"` (kodda `type: ignore` yok; sınırda kendi tiplerimiz dönülüyor).
- **Not (kullanıcıya):** VS Code'un Python yorumlayıcısı hâlâ kök `.venv` (v1). v2 dosyalarında "fastapi kurulu değil" ipuçları bundan. Çözüm: VS Code → `Ctrl+Shift+P` → "Python: Select Interpreter" → `backend\.venv`.
- **Doğrulama:** 15 yeni test (v1 parça sayıları, uç durum PDF'leri, parçalayıcı, temizleyici). `check.ps1` çıkış 0, 35 passed, mypy 12 dosya temiz.
- **Commit:** `F1.3: PDF okuma, temizlik, parçalama (v1 ile 18/168 eşdeğer)`

### 2026-12-12 · F1.2 Hata türleri ve günlük
- **Yapılan:** `app/core/errors.py`: `AppError` (code, http_status, user_message, detail, `to_dict()`), `PdfUnreadable/Encrypted/NoText`, `DocumentExists/NotFound`, `OllamaUnavailable`, `ModelMissing` (`ollama pull` komutlu), `ProviderError`. v1 mesajları birebir. `map_ollama_error()`: bağlantı → Ollama kapalı, 404 → model eksik (ad hata metninden), diğerleri → sağlayıcı hatası. `core` katmanı ollama/httpx içe aktarmıyor. `app/core/logging.py`: konsol + `data/logs/app.log` (2 MB × 5 dosya döner).
- **Doğrulama:** 13 yeni test (her hata sınıfının kodu, durumu, mesajı; eşleme senaryoları; Türkçe karakterli günlük satırı dosyada). `check.ps1` çıkış 0, 20 passed.
- **Commit:** `F1.2: hata türleri ve günlük`

### 2026-12-12 · F1.1 Ayarlar
- **Yapılan:** `app/core/config.py`: pydantic-settings, `ADA_` öneki, kökteki `.env`, `PROJECT_ROOT` mutlak; türetilen yollar (`db_path`, `chroma_dir`, `documents_dir`, `logs_dir`), `ensure_dirs()`, önbellekli `get_settings()` (göreli `ADA_DATA_DIR` köke göre çözülür). v1 ayarları varsayılan. Yeni ayarlar: `clean_mode` (varsayılan `none`, v1 eşdeğerliği için), `embed_num_gpu` (V4), embedding önekleri (boş), `vector_distance=l2` (v1/langchain-chroma varsayılanı), BİLGE yolları. `.env.example`. `tests/conftest.py`: **otomatik fikstür her testte `ADA_DATA_DIR`'i geçici klasöre yönlendirir.**
- **Sapma:** PLAN'da `BILGE_MODEL_PATH` gibi önek siz adlar geçiyordu; tutarlılık için hepsi `ADA_` önekli (`ADA_BILGE_MODEL_PATH`…).
- **Doğrulama:** 6 yeni test (çalışma klasörü değişince de aynı mutlak yol, göreli yol çözümü, v1 varsayılanları, klasör oluşturma). `check.ps1` çıkış 0, 7 passed.
- **Commit:** `F1.1: ayarlar ve mutlak yollar`

### 2026-12-12 · F0.1 tamamlama + Faz 1 başlangıcı
- **Yapılan:** Kullanıcı onayıyla kökteki kopya `Proje_Durumu_2026-12-10.md` ve `Veri/yedek_faz6/` silindi; `git status` temiz. Kullanıcı "Faz 1'e başla" dedi.
- **Kullanıcı yönergesi:** "Gereksiz kalacak dosyaları silmekten çekinme." Uygulama: tamamen gereksiz dosyalar görüldükçe silinir. Legacy kod (`Kod/`, `.streamlit/`, `Gorseller/`, `Veri/`) K-10 gereği yedek olarak F9'a kadar kalır; F9.3'te silinir.

### 2026-12-12 · F0.8 Faz 0 kapanışı
- **Yapılan:** Son kontroller, `docs/walkthrough/faz0.md` (Hasan için anlatım), `v2-faz0` etiketi.
- **Doğrulama:**
  - `scripts\check.ps1` → ruff check, ruff format, mypy, pytest **OK**, çıkış 0.
  - Legacy uygulama: Streamlit sunucusu açmadan `AppTest.from_file("Kod/arayuz.py").run()` (kök `.venv`). Exception 0, hata kutusu 0; başlık "Akıllı Doküman Analizi", 4 sekme, model seçici `[ministral-3:3b, ministral-3:8b]`. **Bozulmadı.**
- **Faz kabulü:** v1 etiketi ✓ · Node + backend ortamı ✓ · iki spike belgesi ölçülmüş sayılarla ✓ · legacy sağlam ✓.
- **Gözlem:** v1 kütüphanesinde şu an yalnızca `isg_kanunu_6331.pdf` var (`deneme.pdf` yok, `Veri/dokumanlar`'da 1 PDF). Faz 0 öncesi durum; v1'in A4 sorununun bir örneği daha. v2'ye göçte (F4.4) eksik doküman `Veri/deneme.pdf`'ten yeniden eklenir.
- **Açık kalan:** F0.1'deki iki silme işlemi kullanıcı eylemi bekliyor (engelleyici değil).
- **Commit:** `F0.8: Faz 0 kapanışı` + etiket `v2-faz0`

### 2026-12-12 · F0.7 Spike: liquid-glass
- **Yapılan:** Kayıt defteri JSON'ları, GitHub repo ve 16 bileşen sayfası okundu. Sonuçlar `docs/spikes/liquid-glass.md`'de (kurulum, sürüm sabitleri, bileşen → arayüz eşlemesi, tuzaklar).
- **Sabitler:** `shadcn@4.24.1`, `@ui-sdk/core@0.1.0-beta.13`, `@ui-sdk/react@0.1.0-beta.13` (tam), React ^19.2, Tailwind ^4.3. 39 dosya kopyalanıyor, MIT.
- **Düzeltilen varsayım:** Cam yüzeyler tek **paylaşılan** WebGL bağlamı kullanıyor. Ayrı çizici yalnızca Slider/Switch/Checkbox'ta (muhtemelen kontrol başına bağlam). PLAN G2 düzeltildi, kesin sayı F5.2'de ölçülecek.
- **Tasarım kararları:** Composer için kendi textarea'mız (GlassInput tek satır); atıf için kendi tooltip'imiz (GlassPopover tetikleyiciyi gizliyor); durum rozetleri düz CSS (GlassBadge kayan yazılı); sohbet aramada GlassInput (GlassSearch fazla karmaşık). Varsayılan İngilizce etiketler ve mavi renk sarmalayıcılarda Türkçe ve marka yeşiliyle değiştirilecek.
- **Doğrulama:** Belgedeki her prop ve sürüm, okunan sayfa/JSON'a dayanıyor; doğrulanamayanlar belgede ayrı listelendi (F5.2'ye devredildi).
- **Commit:** `F0.7: liquid-glass spike'ı`

### 2026-12-12 · F0.6 Spike: BİLGE
- **Yapılan:** llama-server (build 13191) BİLGE ile başlatıldı (PID 15136, iş bitince kapatıldı, VRAM 237 MiB'e döndü). 63'lük setten 8 soru, iki istem şablonuyla ölçüldü. BİLGE yüklüyken embeddinggemma GPU ve CPU modunda ölçüldü. Lisans okundu. Ayrıntılar `docs/spikes/bilge.md`'de.
- **Sayılar:** Hazır olma 5,9 sn. VRAM 5.576/6.141 MiB (BİLGE ~5,25 GB, f16 KV, `-c 4096 -np 1 -ngl 99 -fa on`). **~32,5 t/s** (önceki llama-cli ölçümü 20,1). ~800 token istem işleme ~400 ms. Embedding BİLGE yanında GPU'da: sorgu 28 ms, 32'lik paket 0,40 sn; CPU'da 41 ms / 3,85 sn. Embedding sonrası BİLGE hızı değişmedi.
- **Kritik bulgular:**
  - CUDA DLL'leri eski PATH'li süreçlerde bulunamıyor (`0xC0000135`) → F3.2'ye "CUDA bin'i PATH'e açıkça ekle" maddesi eklendi.
  - **İstem biçimi:** PLAN'daki ilk `rag_base` taslağı (A) 8 sorunun 6'sında durmadı (256 token boyunca sahte `[5] …` kaynakları yazdı) ve 4 yanlış "yok" verdi. Düzeltilmiş şablon (B: 3 dengeli örnek, örnek başına 3 kaynak, stop `\n\n`, `\n[`) → 8/8 durdu, 0,7–2,4 sn, 3 doğru + 1 kısmen + 2 yanlış, "yok" 2/2. PLAN §5.2 güncellendi.
  - "Yok" cümlesi her zaman birebir gelmiyor ("…cevaplanmamıştır") → F3.5'te kalıp tabanlı tespit.
  - Lisans `bilge-community-1.0`: akademik ve yerel kullanım serbest; TÜBİTAK onayı ima edilmez; BibTeX atfı; arayüzde "Bilge ile geliştirilmiştir" notu (PLAN F6.4'e eklendi, R5 kapandı).
- **Kararlar:** V4 → embedding varsayılan GPU, `EMBED_NUM_GPU=0` ile CPU seçeneği. KV q8 gerekmedi. Ölçümlerde sıcaklık 0 + sabit seed (0,1'de cevaplar değişti).
- **Doğrulama:** Ölçüm tabloları `docs/spikes/bilge.md`'de; sunucu kapandı (`Get-Process 15136` → yok).
- **Commit:** `F0.6: BİLGE spike'ı`

### 2026-12-12 · F0.5 Python v2 ortamı
- **Yapılan:** `backend/pyproject.toml`: 11 doğrudan bağımlılık (fastapi, uvicorn, pydantic, pydantic-settings, python-multipart, sqlalchemy, chromadb, ollama, httpx, pymupdf, langchain-text-splitters) + `[dev]` (pytest, pytest-cov, ruff, mypy). Ruff, mypy (strict) ve pytest ayarları içinde. `backend\.venv` (Python 3.13) kuruldu, `pip install -e "backend[dev]"`. `backend/requirements.lock` (119 paket, UTF-8). `backend/app/__init__.py` + duman testi. `scripts/check.ps1`: backend kontrolleri, `frontend/package.json` varsa frontend kontrolleri, özet tablo, çıkış kodu.
- **Sürümler:** fastapi 0.168.0, uvicorn 0.56.0, pydantic 2.14.4, SQLAlchemy 2.1.10, chromadb 1.5.9 (v1 ile aynı), ollama 0.6.5, httpx 0.29.0, pymupdf 2.2 (v1 ile aynı), langchain-text-splitters 1.2.0 (v1 ile aynı), ruff 0.17.7, mypy 2.4.1, pytest 9.2.0.
- **Bulgular / kararlar:**
  - Windows PowerShell 5.1, BOM'suz `.ps1` dosyalarını ANSI okuyup Türkçe karakterleri bozuyor. `.ps1` dosyaları **UTF-8 BOM** ile kaydedilir; kural `.editorconfig`'e eklendi.
  - PLAN K-03'teki "128 → ~25 paket" tahmini yanlıştı: toplam 119 (chromadb'nin alt bağımlılıkları). Karar kaydı düzeltildi; kazanç netlikte.
  - `rank-bm25` bilerek eklenmedi; F2 deneyi kazanırsa eklenecek (bağımlılık politikası).
- **Doğrulama:** `scripts\check.ps1` → ruff check OK, ruff format OK, mypy OK (1 dosya), pytest 1 passed, **çıkış 0**.
- **Commit:** `F0.5: backend Python ortamı ve check.ps1`

### 2026-12-12 · F0.4 Klasör iskeleti
- **Yapılan:** `backend/`, `frontend/`, `eval/`, `scripts/`, `docs/spikes/`, `docs/walkthrough/`, `docs/adr/` oluşturuldu. Her birinde amaç, alt klasörler ve hangi fazda dolacakları anlatan README var. Alt klasörler (ör. `backend/app/rag/`) içerikleriyle birlikte ilgili fazlarda açılacak (boş klasör Git'te tutulmaz).
- **Doğrulama:** Ağaç PLAN §4.3'ün üst seviyesiyle uyumlu. `data/` bilerek oluşturulmadı: git dışıdır, uygulama ilk açılışta kendisi oluşturur (F1.1).
- **Commit:** `F0.4: v2 klasör iskeleti`

### 2026-12-12 · F0.3 Node.js LTS
- **Yapılan:** `winget install --id OpenJS.NodeJS.LTS --exact` → Node.js **v26.15.0** (LTS), `C:\Program Files\nodejs\`. Kurulum yönetici onayı istedi, verildi.
- **Doğrulama:** `node -v` → v26.15.0 (≥ 22 ✓), `npm -v` → 11.21.3, `npx -v` → 11.21.3.
- **Not:** Açık olan terminaller ve VS Code yeni PATH'i görmez; `node` bulunamazsa VS Code'u kapatıp açın. npm önbelleği `C:\Users\Hasan PÖL\AppData\Local\npm-cache` ("Ö" içeriyor, risk R11). Sorun çıkarsa: `npm config set cache C:\npm-cache`.
- **Commit:** `F0.3: Node.js LTS kuruldu`

### 2026-12-12 · F0.2 Repo hijyeni
- **Yapılan:** `.gitattributes` (her şey `text=auto eol=lf`; `.bat/.cmd/.ps1` CRLF; pdf, görsel, docx, gguf, font ikili), `.editorconfig` (UTF-8, LF, Python 4 boşluk, diğerleri 2), `.gitignore` v2 için genişletildi (backend/.venv, node_modules, frontend/dist, data/, .env, önbellekler). `git add --renormalize .` ayrı commit'te.
- **Bulgular:** Sistem genelinde `core.autocrlf=true` (Git for Windows varsayılanı). `Kod/test_calistir.py` depoda CRLF'li ve Git tarafından **ikili** sanılıyordu, bu yüzden diff'leri hiç görünmüyordu. Renormalize yalnızca bu dosyayı değiştirdi. `Veri/devam_sonuclari_ilk.csv` hücre içi satır sonları yüzünden "mixed" görünüyor; içerik olduğu için dokunulmadı.
- **Doğrulama:** `git diff --cached --ignore-cr-at-eol --stat` → 0 satır (fark yalnızca satır sonu). Sonrasında `git ls-files --eol`: 51 `i/lf`, 15 `i/-text` (ikililer), CRLF'li dosya kalmadı.
- **Commit:** `F0.2: .gitattributes, .editorconfig ve .gitignore` + `F0.2: satır sonu normalizasyonu` + bu kayıt

### 2026-12-12 · F0.1 v1'i dondur
- **Yapılan:** `v1-streamlit` etiketi (annotated) `37fbb8f`'a atıldı. Plan belgeleri (PLAN, ILERLEME, AGENTS, CLAUDE) ve `Veri/sonuclar_faz5_once.csv` (v1-Faz 5 öncesi sonuçlar) commit'lendi.
- **Silinmeden önce kontrol edildi:** `Veri/yedek_faz6/` içinde canlıda olmayan tek sohbet `20261211_111207.json` ("Embedding nedir?" test sohbeti); `kayit.csv` yedekleri 127 ve 165 satır, canlı `kayit.csv` 335 satır. Canlı kütüphane yerinde (`vektor_db` 5,7 MB, `dokumanlar` 1 PDF, `sohbetler` 2 JSON).
- **Sapma:** Silme komutu izin sisteminde reddedildi, kullanıcıya bırakıldı (AÇIK SORULAR).
- **Doğrulama:** `git tag -n1` → `v1-streamlit` görünüyor.
- **Commit:** `F0.1: plan belgeleri ve v1 etiketi`

### 2026-12-12 · Planlama (P)
- **Yapılan:** v1 kodu tamamen incelendi (`rag.py`, `arayuz.py`, `kayit.py`, `sohbetler.py`, `olcum.py`, durum notu). BİLGE GGUF başlığı okundu. liquid-glass belgeleri incelendi. `docs/PLAN.md`, `docs/ILERLEME.md`, `AGENTS.md` ve `CLAUDE.md` oluşturuldu.
- **Bulgular:**
  - BİLGE GGUF: mimari `qwen3`, 9,0B, bağlam 40.960, tokenizer ön işleyicisi `bilge` (standart llama.cpp/Ollama tanımaz, özel derleme şart), **`chat_template` yok → Base model**. Önerilen örnekleme temp 0,6 / top_p 0,9 / repeat 1,1. Lisans `bilge-community-1.0`. imatrix Türkçe veriyle.
  - Sunucu: `C:\AI\llama-bilge\build\bin\Release\llama-server.exe` (ve `llama-cli.exe`) mevcut.
  - GPU: RTX 4050 Laptop, 6141 MiB. Ollama modelleri: `ministral-3:3b` (3,0 GB), `ministral-3:8b` (6,0 GB), `embeddinggemma` (621 MB).
  - Node.js / npm kurulu **değil**.
  - liquid-glass: npm paketi yok, shadcn kayıt defteriyle kopyalanıyor (`.../r/liquid-glass.json`). Gereksinimler: React 19, Tailwind v4, `@/` takma adı, `@ui-sdk/core` + `@ui-sdk/react` (beta). WebGL2 kullanıyor, yoksa düz CSS'e düşüyor. Slider, Switch ve Checkbox ayrı WebGL bağlamı açıyor. MIT, v3.4 Beta.
  - Kökteki `Proje_Durumu_2026-12-10.md`, `Notlar/` altındakiyle birebir aynı (takip dışı kopya).
- **Doğrulama:** – (sadece belge)
- **Commit:** yok, F0.1'de yapılacak
