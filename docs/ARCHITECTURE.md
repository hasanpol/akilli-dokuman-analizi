# Mimari

Akıllı Doküman Analizi v2'nin yapısı. Bu belge, kodun bugünkü hâlini anlatır. Tasarım gerekçeleri ve karar geçmişi [PLAN.md](PLAN.md) §4–§5 ve §11'de, ölçümler [RESULTS.md](RESULTS.md)'de.

## Genel görünüm

```
 Tarayıcı ── React 19 + TypeScript + Tailwind v4 + liquid-glass (WebGL2)
    │   REST (JSON)  +  SSE (cevap akışı, yükleme ilerlemesi)
    ▼
 FastAPI (backend/app) · tek süreç, port 8000, derlenmiş arayüzü de sunar
    api/routes ──► services/ ──► rag/ (ingestion · retrieval · query · prompting · generation)
                       │             │
                       │             └─► llm/ ModelManager ─┬─► Ollama: ministral-3:3b, embeddinggemma (CPU)
                       │                                    ├─► llama-server (alt süreç): Ministral 8B ya da BİLGE 9B
                       │                                    └─► llama-server (alt süreç): yeniden sıralayıcı
                       └─► storage/ ── SQLite (data/app.db) · Chroma (data/chroma) · PDF (data/documents)
```

Her şey tek bilgisayarda çalışır, internete çıkılmaz: fontlar yerel, Chroma telemetrisi kapalı. Node.js yalnız arayüzü derlemek için gerekir. Çalışırken FastAPI `frontend/dist`'i kendisi sunar (`app/api/frontend.py`).

## Katmanlar ve bağımlılık kuralı

Bağımlılık yalnızca içe doğrudur: `api → services → rag / llm / storage`. `rag/` FastAPI'yi tanımaz; ölçüm betikleri (`eval/runners`) de aynı `rag/` ve `services/` kodunu kullanır. Böylece ölçülen hat, kullanıcının kullandığı hatla aynıdır.

| Paket | Sorumluluk | Önemli dosyalar |
|---|---|---|
| `app/core` | Ayarlar (`.env`, `ADA_` önekli ortam değişkenleri, mutlak yollar), hata türleri, günlük | `config.py`, `errors.py`, `logging.py` |
| `app/api` | HTTP uç noktaları, istek/yanıt şemaları, SSE, Türkçe hata biçimi, statik arayüz | `routes/*`, `schemas/*`, `sse.py`, `errors.py`, `frontend.py` |
| `app/services` | İş akışları: doküman ekleme kuyruğu, sohbet, Laboratuvar araması, sorgu kaydı, v1 göçü | `ingestion.py`, `jobs.py`, `chat.py`, `search.py`, `query_log.py`, `container.py` |
| `app/rag` | Çatıdan bağımsız RAG çekirdeği | aşağıda |
| `app/llm` | Ortak model arayüzü, iki sağlayıcı, model kayıt defteri, VRAM politikası | `base.py`, `ollama_provider.py`, `llamacpp_provider.py`, `process.py`, `manager.py`, `registry.py` |
| `app/storage` | SQLAlchemy modelleri ve depolar, Chroma adaptörü, PDF dosya deposu | `models.py`, `repositories/*`, `vector_store.py`, `file_store.py` |

`rag/` alt paketleri:

| Alt paket | Ne yapar |
|---|---|
| `ingestion` | PDF yükleme (PyMuPDF), isteğe bağlı temizlik, madde sınırından parçalama (`article`, 1200/100), parmak izi (SHA-256'nın ilk 16 hanesi) |
| `embedding` | Ollama embedding istemcisi; 32'lik gruplar hâlinde. Sorgu CPU'da; belge yüklenirken geçici olarak GPU'da (F14.7) |
| `retrieval` | Varsayılan `rerank`: dense (Chroma) + BM25 adayları `bge-reranker-v2-m3` ile yeniden sıralanır (`reranked.py`). Deney için `dense`, `bm25`, `hybrid`, `mmr` da var; `factory.py` ayardan seçer |
| `query` | Arama metni: önceki sözlerle birleştirme (`followup.py`), günlük dil → mevzuat dili sözlüğü (`glossary.py`), fakülteye özel belgeler (`units.py`), özet isteği ve talimat sızdırma tanıma (`intent.py`) |
| `prompting` | Sürümlü istem şablonları (`templates/*.md`, ör. `rag_chat@v4`), örnek soru-cevaplar, çıktı dilbilgisi (`rag_sections.gbnf`), numaralı kaynaklarla bağlam kurucu, token bütçesi |
| `generation` | Bölümlü cevabı ayırma (`structured.py`), hesap denetimi (`arithmetic.py`), "dokümanda yok" tespiti, atıf (`[1]`) ayrıştırma, cevap durumu (`postprocess.py`) |
| `tables` | Tablo soruları (F16, K-52): sütun türleri (`data.py`), modelin seçtiği plan ve dilbilgisi (`plan.py`), planı SQL'e çevirip hesaplama (`query.py`) |

## Bir sorunun yolculuğu

1. Arayüz `POST /api/conversations/{id}/messages` gönderir: soru, model, sıcaklık, kapsam (seçili dokümanlar).
2. `ChatService` kullanıcı mesajını kaydeder, son 3 soru-cevabı geçmiş olarak alır.
3. `ModelManager.ensure_ready()` modeli ve yeniden sıralayıcıyı hazırlar (gerekirse `status` olayı: "Ministral 8B yükleniyor…"). Kapsam boşsa arama atlanır, genel sohbet istemi kullanılır.
   Tablo sorusu (F16): kapsamda uzun bir Excel/CSV varsa aramadan önce `services/tables.py` modele hesap planı seçtirir. Plan çıkarsa cevabı SQLite hesaplar ve yolculuk burada biter; çıkmazsa arama sürer. Kapsamda başka belgeler de varsa plan yalnız soru tablonun sözcüklerini taşıyorsa sorulur.
4. Önceki sözler arama metnine katılır. `Retriever` kapsamdaki dokümanlarda arar ve sıralar; bağlam kurucu en iyi parçaları (en çok 9500 karakter) belge belge, numaralı kaynaklar olarak isteme koyar. Arayüze `meta` olayı gider (kaynaklar, arama metni).
5. Model ailesine ve moda göre şablon seçilir: sohbet modelleri için mesaj listesi (`rag_chat@v4`; yorumlu modda `rag_analysis@v4`, cevap + **Değerlendirme**), BİLGE için few-shot tamamlama metni (`rag_base@v1`). Soru "bu dokümanı özetle" türündeyse (`rag/query/intent.py`, ≤3 doküman) arama yapılmaz; cevap aşağıdaki doküman analizidir.
6. Model önce dayandığı hükmü, sonra değerlendirmesini, en son cevabı yazar. İlk ikisi `status` olaylarıyla bildirilir ve `metrics.basis` içinde saklanır; `token` olarak yalnız cevap akar. Değerlendirmede yanlış hesap bulunursa cevap gösterilmeden, doğru sonuçla bir kez yeniden yazdırılır.
7. Son işlem durumu belirler (`answered`, `not_found`, `stopped`, `error`). Mesaj ve sorgu kaydı SQLite'a yazılır, `done` olayı gider. Bağlantı koparsa üretim durur, eldeki yarım cevap `stopped` olarak saklanır.

## Doküman ekleme

`POST /api/documents` her dosya için bir iş (job) açar ve hemen döner. `IngestionQueue` dosyaları sırayla işler: okuma, parçalama, 32'lik gruplarla embedding, Chroma'ya yazma. İlerleme `GET /api/jobs/{id}/events` (SSE) ile akar. Aynı parmak izine sahip PDF ikinci kez işlenmez. Yarıda kalan iş açılışta temizlenir. Her doküman, işlendiği ayarların özetini (`index_version`) taşır. Ayar değişirse arayüz "Güncelleme gerekli" der ve `python -m app.cli reindex` yalnız eskimiş dokümanları yeniden işler.

## Veri

| Yer | İçerik |
|---|---|
| `data/app.db` (SQLite) | `documents`, `ingestion_jobs`, `conversations`, `messages` (kaynaklar ve ölçümler JSON), `query_logs`, `meta` (`schema_version`, `index_version`) |
| `data/chroma/` | Parça vektörleri ve metinleri (doküman kimliği, dosya adı, sayfa, sıra etiketleriyle) |
| `data/documents/<parmak_izi>.pdf` | Yüklenen PDF'in kopyası (önizleme ve yeniden indeksleme için) |
| `data/documents/<parmak_izi>.tables.db` | Uzun Excel/CSV tablolarının satırları (SQLite, salt okunur açılır) |
| `data/logs/` | Uygulama günlüğü |
| `data/v1-arsiv/` | v1'in eski kütüphanesi ve sohbetleri (salt okunur arşiv) |

Veri klasörü `ADA_DATA_DIR` ile değiştirilebilir. Testler ve ölçümler her zaman geçici bir klasör kullanır.

## Modeller ve ekran kartı belleği

`registry.py` üç modeli tanımlar: `ministral-8b` (varsayılan), `ministral-3b` (Ollama) ve `bilge-9b` (Base ailesi). 6 GB VRAM'de aynı anda tek üretim modeli tutulur; model değişince önceki boşaltılır.

- **8B** `.env`'deki IQ4_XS GGUF dosyasıyla `llama-server`'da, bütünüyle GPU'da çalışır. Dosya yoksa ya da sunucu açılamazsa Ollama'daki 8B kullanılır (daha yavaş).
- **Yeniden sıralayıcı** Ministral modellerinin yanında ikinci bir `llama-server`'dır. BİLGE'nin yanına sığmadığı için o seçilince kapanır; arama onsuz sürer.
- **Embedding** CPU'da çalışır; ekran kartı modele kalır.
- Kullanılmayan sunucular kapanır: BİLGE 15, 8B ve sıralayıcı 60 dakika sonra. Uygulama yalnız kendi başlattığı süreçleri kapatır; uygulama ansızın kapanırsa Windows Job Object onları da kapatır (`job_object.py`).

## Çok biçimli okuma ve doküman analizi (Faz 10)

`rag/ingestion/formats/` her dosyayı aynı çıktıya çevirir: sayfa metinleri (`list[Page]`) + önizleme PDF'i. Arama, parçalama ve atıf bu ortak çıktı üzerinde çalışır; biçim ne olursa olsun "sayfa N" önizlemedeki sayfadır (K-30). Okuyucular: `pdf.py` (sayfa başına "OCR gerekli mi" kararı), `ocr.py` (PyMuPDF'in Tesseract'ı, `tessdata_fast` tur+eng, otomatik döndürme; K-31), `word.py`, `slides.py`, `sheets.py` (satırlar başlıklarıyla), `text.py` (kodlama tespiti: BOM, UTF-16, UTF-8, Windows-1254), `image.py`, `office_images.py` (gömülü resimlerde OCR), `legacy.py` (LibreOffice ile .doc/.ppt/.xls, isteğe bağlı). Office biçimleri HTML'e dökülüp PyMuPDF Story ile PDF'e dizilir; hangi bloğun hangi sayfaya düştüğü kaydedilir. Dosya deposu önizlemeyi (`<id>.pdf`), orijinali (`<id>.original.<uzantı>`) ve sayfa metinlerini (`<id>.pages.json`) tutar.

`services/analysis.py` doküman analizini map-reduce ile yapar: sayfalar bağlam bütçesine sığan bölümlere ayrılır, her bölümden `(s. N)` atıflı notlar çıkarılır (`doc_notes@v1`), notlar gerekirse yoğunlaştırılır, sonra rapor yazılır (`doc_report@v1`: Özet / Ana konular / Önemli bilgiler / Değerlendirme). Rapor `document_analyses` tablosunda doküman + model başına saklanır; doküman silinince silinir. Sınıra takılan rapor görünür bir notla işaretlenir.

## API

Belge, uygulama çalışırken `http://127.0.0.1:8000/docs` adresindedir (OpenAPI). Arayüzün TypeScript tipleri bu şemadan üretilir (`npm run gen:api` → `frontend/src/types/api.gen.ts`).

| Uç nokta | İş |
|---|---|
| `GET /api/health` | Veritabanı, Ollama, llama-server durumu |
| `GET /api/models` · `POST /api/models/{id}/activate` | Model durumları (`ready`/`loading`/`offline`/`missing`), etkinleştirme |
| `GET/POST /api/documents` · `GET/DELETE /api/documents/{id}` · `…/pages` · `…/chunks` · `…/file` (önizleme PDF) · `…/original` | Kütüphane |
| `GET /api/documents/formats` | Desteklenen uzantılar, OCR ve LibreOffice kurulu mu |
| `GET/POST /api/documents/{id}/analysis` | Saklı analiz raporu; yeni rapor SSE ile (`status`… → `token`… → `done`/`error`, `force`) |
| `GET /api/jobs` · `GET /api/jobs/{id}/events` | Yükleme işleri ve ilerleme (SSE) |
| `POST /api/search` | Laboratuvar: yöntem sıraları, skorlar, istem önizlemesi |
| `GET/POST /api/conversations` · `GET/PATCH/DELETE /api/conversations/{id}` · `…/export` | Sohbetler |
| `POST /api/conversations/{id}/messages` | Soru gönder (`mode`: `strict` · `analysis`), cevabı SSE ile al (`status` → `meta` → `token`… → `done`/`error`) |
| `GET /api/logs/export.csv` | Sorgu kaydı (Excel uyumlu) |

Hata yanıtı her zaman aynı biçimdedir: `{"code": "PDF_ENCRYPTED", "message": "<Türkçe>", "detail": "<teknik>"}`.

## Arayüz

`frontend/src` özellik öncelikli düzenlenmiştir. Bir özelliğin bileşeni, hook'u ve testi aynı klasörde durur.

| Klasör | İçerik |
|---|---|
| `app/` | Yönlendirme (`/chat/:id`, `/documents/:id`, `/lab`), tercihler, genel CSS |
| `components/layout` | Uygulama kabuğu, kaydırma yönüne duyarlı üst çubuk, kenar menüsü (Ctrl+B), mobil çekmece |
| `components/ui` | Cam bileşen sarmalayıcıları. `components/liquid-glass` satıcı kodudur, düzenlenmez |
| `features/chat` | Sohbet sayfası, SSE akışı ve Durdur (`useChatStream`), mesajlar ve atıflar, kaynak paneli, composer |
| `features/conversations` | Sohbet listesi, tarih gruplaması |
| `features/documents` | Kütüphane, yükleme kuyruğu, önizleme/analiz/metin/parça ayrıntısı (`AnalysisPanel`) |
| `features/lab` | Arama yöntemleri karşılaştırması, deney tablosu (`eval/results/experiments.csv` derlemeye gömülür) |
| `lib/` | API istemcisi, SSE ayrıştırıcı, biçim listesi (`formats.ts`), Türkçe metinler |

Sunucu durumu TanStack Query'de, küçük arayüz durumları (kenar menüsü, model, sıcaklık, cevap modu) Zustand'da tutulur. Sayfalar ayrı paketlere bölünür. İlk yükleme bütçesi 300 kB gzip, `npm run build` sırasında denetlenir. WebGL yoksa cam bileşenler düz CSS'e düşer. Hareket azaltma tercihine uyulur.

## Değerlendirme

`eval/runners` üç ölçüm içerir: `retrieval` (Recall@k, MRR), `generation` (üç model, 8B hakem puanı, "yok" tespiti, ilk token süresi) ve `followup` (devam soruları). Her koşu `eval/results/experiments.csv`'ye bir satır, `eval/results/runs/<etiket>.csv`'ye soru soru sonuç yazar. Kural: arama, istem ya da model ayarı değişikliği kalite kapısını geçmeden varsayılan olmaz (PLAN §1, §5.4).

## Kalite

`scripts/check.ps1` sekiz kontrolü çalıştırır: ruff (lint ve biçim), mypy, pytest, ESLint, tsc, Vitest, derleme ve paket bütçesi. `app/rag` ve `app/services` test kapsamı %97. Ollama ve BİLGE gerektiren testler işaretlidir (`-m ollama`, `-m bilge`) ve varsayılan koşuda seçilmez.
