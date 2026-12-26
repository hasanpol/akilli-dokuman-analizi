# Akıllı Doküman Analizi v2: Ana Plan

| | |
|---|---|
| Belge | Ana proje planı. Tek doğruluk kaynağı: **ne** yapılacak, **nasıl** kabul edilecek |
| İlerleme | [`docs/ILERLEME.md`](ILERLEME.md): **nerede** kaldık |
| Ajan kuralları | [`AGENTS.md`](../AGENTS.md): kod ajanları nasıl çalışır |
| Sürüm | 1.2 · 14 Aralık 2026 (Faz 11 hız ve doğruluk, Faz 12 arayüz eklendi) |
| Başlangıç noktası | `37fbb8f` (v1, Streamlit) → etiket `v1-streamlit` (F0.1'de) |

---

## 0. Bu plan nasıl kullanılır

- Kullanıcının tek komutu: **"Faz N'e başla"**. Ajan Faz N'in adımlarını sırayla yapar. Her adımdan sonra ILERLEME'yi günceller ve commit atar. Faz bitince durur ve rapor verir; bir sonraki faza kendiliğinden geçmez.
- Diğer komutlar: **"Devam et"** (ILERLEME'deki sıradaki adımdan), **"Durum?"** (kısa özet).
- **Numaralandırma:** Bu plandaki fazlar **Faz 0–9**'dur. v1 dönemindeki "Faz 0–7" (Mükemmelleştirme Planı) ve "Arayüz Faz 1–6" bundan sonra **v1-Faz N** diye anılır.
- Plan değişirse bu dosya güncellenir ve §11 Karar kaydına bir satır eklenir.
- Adım kimlikleri `F<faz>.<adım>` biçimindedir (ör. `F3.4`). Commit mesajları, ILERLEME ve konuşmalar bu kimlikleri kullanır.

---

## 1. Ürün vizyonu ve kalite kapıları

**Vizyon:** Türkçe PDF dokümanlarına tamamen yerelde (internetsiz, ücretsiz) çalışan, her cevabın kaynağını gösteren, güvenilir bir soru-cevap asistanı. Jüride hem ürün olarak kullanılabilmeli hem de iç işleyişi (arama, istem, ölçüm) gösterilebilmeli.

| Kullanıcı | İhtiyacı |
|---|---|
| Son kullanıcı (doküman okuyucu) | PDF'i bırakıp soru sormak, cevabın hangi sayfadan geldiğini tek tıkla görmek |
| Jüri / hoca | Sistemin nasıl çalıştığını görmek, ölçülmüş sonuç görmek, kodu sorgulamak |
| Hasan (geliştirici ve sunucu) | Kodu kendi cümleleriyle anlatabilmek, demoda sürpriz yaşamamak |

**Kalite kapıları.** v2 hiçbir ölçütte v1'in gerisine düşemez. v1 sayıları v1-Faz 5 ve v1-Faz 7 ölçümlerinden alınmıştır.

| # | Ölçüt | v1 (ölçülen) | v2 kapı (en az) | v2 hedef |
|---|---|---|---|---|
| Q1 | Recall@4 (57 soru, 63'lük set) | 0,95 | 0,95 | 0,97 |
| Q2 | Recall@1 | 0,72 | 0,72 | 0,80 |
| Q3 | Üretim puanı, 3B (114 üzerinden) | 91 (%80) | 91 | 97 |
| Q4 | Üretim puanı, 8B | 97 (%85) | 97 | 103 |
| Q5 | Yanlış "dokümanda yok", 3B | 4–5 | ≤ 5 | ≤ 3 |
| Q6 | Gerçekten olmayan bilgi soruları ("yok") | 6/6 | 6/6 | 6/6 |
| Q7 | Devam soruları (10) | 8/10 | 8/10 | 9/10 |
| Q8 | İlk token süresi, 3B, model sıcak | ölçülmedi | ≤ 1,0 sn | ≤ 0,6 sn |
| Q9 | 112 sayfalık PDF'i işleme | 19,9 sn | ≤ 25 sn | ≤ 20 sn |
| Q10 | BİLGE 9B | – | Ölçülür ve raporlanır; kontrolsüz üretim (durmama) yok | – |
| Q11 | Kod kalitesi | test/lint yok | `scripts/check.ps1` yeşil, çekirdekte ≥ %80 kapsam | – |
| Q12 | UX | – | §6.3 (T1–T8) ve §6.4 (S1–S8) kabul ölçütleri | – |

Ortam kuralı (K-24): v1 sayıları ölçüldükleri ortama (Ollama sürümü, donanım) bağlıdır. Ortam değişince v1 aynı ortamda yeniden ölçülür; "v1'in gerisine düşmemek" bu yeni ölçümle karşılaştırılır. Q6 sohbet modelleri (3B, 8B) içindir; BİLGE Q10 ile değerlendirilir (K-25).

Sınırlılık (raporda yazılmalı): Test setleri ekip tarafından, dokümanlar bilinerek yazıldı. Hocanın dokümanları gelince yeni test seti gerekir (bkz. §10 B9).

---

## 2. Kapsam

**Kapsamda**
- Python backend'in (FastAPI) sıfırdan, katmanlı mimariyle yazılması. v1'in ölçülmüş davranışları korunur.
- React 19 + liquid-glass arayüzü (Streamlit tamamen kalkar).
- 3 dil modeli: `ministral-3:3b`, `ministral-3:8b` (Ollama), **BİLGE 9B Base** (özel llama.cpp sunucusu).
- RAG kalitesi: sürümlü istem sistemi, hibrit arama denemeleri, kaynak gösterme (atıf).
- Üretim kodunu kullanan değerlendirme altyapısı ve kalite kapıları.
- Kalıcılık (SQLite), v1 verisinin göçü, tek tıkla başlatma, belgeler.

- **Faz 10 (K-29):** çok biçimli doküman (PDF, taranmış PDF ve görüntü OCR'ı, Word, PowerPoint, Excel, CSV, metin, HTML; eski Office biçimleri LibreOffice varsa) ve analiz (yorumlu cevap modu, sayfa atıflı doküman analizi).

**Kapsam dışı** (gerekçeli; §10 Backlog'da aday olarak duruyor)
- BİLGE'ye instruction fine-tuning: 6 GB VRAM'de 9B modelle pratik değil, "gelecek çalışma" olarak raporlanır.
- ~~OCR (taranmış PDF)~~ ve ~~Word/Excel desteği~~: Faz 10'a alındı (K-29).
- Çok kullanıcı, giriş sistemi, bulut dağıtımı, mobil uygulama (arayüz duyarlı/responsive olur).

---

## 3. v1 denetimi: mevcut mimarinin analizi

### 3.1 Korunacaklar (çalışıyor ve ölçülmüş)

| Varlık | Neden korunuyor | v2'deki yeri |
|---|---|---|
| RAG ayarları: parça 500/50, `embeddinggemma`, k=4, num_ctx 4096, geçmiş 3 | v1-Faz 5 deneyleriyle seçildi | Başlangıç yapılandırması. Değişiklik ancak ölçümle (F2) |
| "Yumuşak yok" istemi | 3B doğruluğu %67 → %80 | `rag_chat@v1` olarak birebir taşınır, v2 adayları ona karşı ölçülür |
| Devam sorusu birleştirme | 8/10, model çağrısı yok, uyduramaz | `rag/query/followup.py` |
| Parmak izi (SHA-256[:16]), paketli ekleme, ilerleme, hata olursa geri alma | v1-Faz 3 ve 6'da test edildi | `services/ingestion.py` |
| Türkçe hata mesajları (Ollama kapalı, model yok, bozuk/şifreli/taranmış PDF) | Kullanıcıya ne yapacağını söylüyor | `core/errors.py` hata hiyerarşisi + API hata kodları |
| Test setleri (18 + 63 + devam 12) ve uç durum PDF'leri | Değerlendirmenin temeli | `eval/datasets/` |
| v1 ölçüm sonuçları (`deneyler.csv`, `olcumler/`) | Rapordaki v1 ↔ v2 karşılaştırması | `eval/results/v1/` |
| Kimlik: Çukurova yeşili `#01692C`, logo, kampüs fotoğrafı, sekme başlığı, "Made By Hasan PÖL" | Ürün kimliği | Tasarım belirteçleri (§6.7) |
| Ürün kararı: doküman seçili değilse genel sohbet (Hasan, 10 Aralık) | Bilinçli karar | `general_chat@v1` istemi |
| Ürün kararı: varsayılan model 3B (hız) | v1-Faz 5 kararı | Model kayıt defteri varsayılanı |
| Git geçmişi, masaüstü kısayolu (`Baslat.bat` adı kökte kalır) | Süreklilik | Aynen |

### 3.2 Sorunlar ve hangi fazda çözülecekleri

**A. Mimari**

| # | Sorun (kanıt) | Etki | Faz |
|---|---|---|---|
| A1 | `arayuz.py` 462 satır: ~180 satır CSS, PDF yükleme, kenar menüsü, sekmeler, sohbet akışı ve kayıt aynı dosyada | Değiştirmesi, test etmesi ve anlatması zor | F4–F6 |
| A2 | Streamlit her tıklamada betiği baştan çalıştırıyor. Her etkileşimde kütüphane listesi için **tüm parçaların** metadata'sı çekiliyor (`kutuphane.get(include=["metadatas"])`). PDF Metni sekmesi PDF'i her seferinde yeniden ayrıştırıyor. Kampüs fotoğrafı her seferinde base64 olarak sayfaya gömülüyor | Doküman sayısı arttıkça yavaşlar | F1, F4 |
| A3 | `rag.py` "tanrı modülü" (383 satır): PDF okuma, parçalama, vektör DB, istem, sohbet hafızası, kural tabanlı sezgiler, Ollama sağlık kontrolü ve hata çevirisi tek dosyada | Sorumluluk ayrımı yok | F1–F3 |
| A4 | Göreli yollar (`"Veri/vektor_db"`) çalışma klasörüne bağlı. Testler gerçek kütüphaneyi kullanıyor ve siliyor. Kütüphane iki kez "sebebi bilinmeden" boş bulundu (v1-Faz 4 ve 6) | Veri kaybı riski | F1 |
| A5 | Üretim ve ölçüm kodu ayrı yollarda: `test_calistir.py` bellekteki eski fonksiyonları, arayüz filtreli kütüphane aramasını kullanıyor, `olcum.py` istemleri kopyalıyor | Ölçülen şey, kullanıcının kullandığı şey değil | F2 |
| A6 | Model soyutlaması yok, `ChatOllama` doğrudan arayüzde. Model listesi 3 ayrı dosyada sabit yazılı | Üçüncü sağlayıcı (llama.cpp/BİLGE) eklenemez | F3 |
| A7 | Sohbetler ayrı ayrı JSON, kayıt CSV (Excel açıkken yazılamıyor), kütüphane listesi Chroma etiketlerinden türetiliyor; şema ya da sürüm yok. Embedding değişince kütüphane elle silinmeli | Kırılgan kalıcılık | F1, F4 |
| A8 | `requirements.txt` 128 paketlik bir `pip freeze` (langgraph, kubernetes, langsmith…); doğrudan bağımlılık listesi yok. LangChain sarmalayıcıları fazladan soyutlama katmanı ekliyor | Kurulum ağır, ne neden var belli değil | F0, F1 |
| A9 | Birim testi, linter ve tip kontrolü yok. CRLF/LF karışık (v1-Faz 2'de 42 satırlık değişiklik 666 satır göründü) | Regresyon yalnızca elle yakalanıyor | F0 |
| A10 | Görünüm, Streamlit iç adlarına (`data-testid`) yaslanan CSS ile yapılmış; Streamlit 1.68'e kilitli | Her güncellemede bozulabilir | F5 |

**B. RAG kalitesi**

| # | Sorun (kanıt) | Faz |
|---|---|---|
| B1 | İstem zayıf: 4 satırlık genel sistem talimatı. Kurallar kullanıcı mesajına düz metin olarak ekleniyor. Parça etiketi sadece `[Sayfa N]`: çoklu dokümanda model hangi dosyayı okuduğunu bilmiyor ve atıf yapamıyor | F3 |
| B2 | Ölçülmüş hata türleri isteme yansımamış: yazıyla aralık/sayma ("ellibir ile yüz arası" → 80 kişi), olumsuzluk ("zorunlu değildir" → "evet") | F3 |
| B3 | "Yok" tespiti `"dokümanda yok" in cevap` alt dizgisiyle yapılıyor; cevap durumu (bulundu/bulunamadı) yapısal değil | F3 |
| B4 | Arama sadece yoğun vektörle (dense) yapılıyor: anahtar kelime araması (BM25), çeşitlendirme (MMR) ve skor eşiği yok. Alakasız da olsa hep 4 parça gidiyor. 2. ve 43. sorularda arama kaçırıyor | F2 |
| B5 | Parçalayıcı yapıdan habersiz: kanundaki "MADDE N" sınırlarını ve cümle sonlarını tanımıyor. Örtüşme pratikte çalışmıyor (bölücü satır sonundan bölüyor, satır ~90 karakter > 50) | F2 |
| B6 | `embeddinggemma`'nın sorgu ve doküman için ayrı görev önekleri kullanılmıyor | F2 |
| B7 | Devam sorusu tespiti sabit bir kelime listesine dayanıyor; "Ya cezası?" gibi bağlantı kelimesiz kısa soruları kaçırıyor | F2 |
| B8 | Puanlama tek kişi tarafından elle yapılıyor, otomatik kontrol yok | F3 |
| B9 | Gözlemlenebilirlik yok: arama süresi, ilk token süresi ve istem sürümü ayrı kaydedilmiyor | F3, F4 |

**C. Kullanıcı deneyimi (UX)**

| # | Sorun | Faz |
|---|---|---|
| C1 | Sekme çubuğu sayfayla birlikte kayıp gidiyor. Uzun "PDF Metni" ya da "Parçalar" içinde aşağı inince gezinmeye ulaşmak için en başa dönmek gerekiyor | F5 |
| C2 | Kenar menüsü Streamlit varsayılanı: daraltma, gruplama ve arama yok; doküman satırlarında kutucuk ve çöp kutusu sütunları sıkışık | F5–F7 |
| C3 | Cevap akarken durdurma, yeniden üretme ve kopyalama yok | F6 |
| C4 | Kaynak sadece bir metin satırı ("deneme.pdf – s. 2, 3"). Tıklayıp sayfayı açmak ya da alıntıyı görmek mümkün değil | F6–F7 |
| C5 | Silme işlemleri onaysız (🗑 tek tık) | F6–F7 |
| C6 | Boş durumlar ve ilk kullanım rehberi yok; hatalar kırmızı kutu olarak çıkıyor | F6 |
| C7 | Bilgi mimarisi: "PDF Metni", "Parçalar" ve "Arama Denemesi" geliştirici araçları, ana gezinmede sohbetle eşit ağırlıkta duruyor | F5 |
| C8 | Model hazırlığı görünmüyor: model yüklenirken (8B'nin ilk açılışı) kullanıcı ne olduğunu bilmiyor | F6 |

**D. Operasyon**

| # | Sorun | Faz |
|---|---|---|
| D1 | Ollama'yı açmak kullanıcıya bırakılmış; `Baslat.bat` sadece Streamlit'i açıyor | F9 |
| D2 | Chroma telemetrisi kodda açıkça kapatılmıyor; bu, internetsiz çalışma ilkesiyle çelişiyor | F1 |
| D3 | Kökte `Proje_Durumu_2026-12-10.md` kopyası (Notlar'dakiyle birebir aynı, takip dışı), `Veri/yedek_faz6/` (4,8 MB, "silinebilir" notlu). `Veri/` klasöründe kaynak PDF'ler, test setleri, sonuçlar, çalışma veritabanı ve kayıtlar karışık | F0, F9 |

---

## 4. Hedef mimari

### 4.1 Genel görünüm

```
 Tarayıcı ── React 19 + TypeScript + Tailwind v4 + liquid-glass (WebGL2)
    │   REST (JSON)  +  SSE (cevap akışı, yükleme ilerlemesi)
    ▼
 FastAPI (backend/app)
    api/routes ──► services/ (iş akışları) ──► rag/ (ingestion · retrieval · query · prompting · generation)
                         │                         │
                         │                         └─► llm/ ModelManager ─┬─► Ollama: ministral-3:3b, ministral-3:8b, embeddinggemma
                         │                                                └─► llama-server (alt süreç): BİLGE 9B Base
                         └─► storage/ ── SQLite (dokümanlar, sohbetler, mesajlar, kayıtlar, meta)
                                        ├─ Chroma (vektörler)
                                        └─ data/documents/<parmak_izi>.pdf
```

Üretim modunda FastAPI derlenmiş frontend'i (`frontend/dist`) aynı porttan (8000) sunar. **Node.js yalnızca geliştirmede gerekir**, demo bilgisayarında çalışma anında gerekmez.

### 4.2 Teknoloji yığını

| Katman | Seçim | Gerekçe |
|---|---|---|
| Backend çatısı | FastAPI + Uvicorn | Tipli, SSE akışı kolay, OpenAPI'den TypeScript tipleri üretilebilir |
| Ayarlar | pydantic-settings + `.env` | Makineye özel yollar (BİLGE) koda girmez |
| Kalıcılık | SQLite + SQLAlchemy 2 | Tek dosya, kurulumsuz, şemalı; JSON ve CSV'nin yerine geçer |
| Vektör DB | chromadb (doğrudan, LangChain'siz) | Mesafe türü ve telemetri açıkça denetlenir |
| PDF | PyMuPDF | v1'de kanıtlandı |
| Parçalama | `langchain-text-splitters` (sadece bu paket) | v1 eşdeğerliği için aynı bölücü |
| Sözcüksel arama | `rank-bm25` (F2 deneyi kazanırsa) | Hafif, saf Python |
| LLM istemcileri | `ollama` (resmî istemci), `httpx` (llama-server) | Soyutlamayı biz yazarız, sade ve anlatılabilir |
| Frontend | Vite + React 19 + TypeScript (strict) | liquid-glass React 19 istiyor |
| Stil | Tailwind CSS v4 | liquid-glass Tailwind v4 istiyor |
| Cam bileşenler | liquid-glass (`npx shadcn@4.24.1 add …/r/liquid-glass.json`, MIT) + `@ui-sdk/core@0.1.0-beta.13`, `@ui-sdk/react@0.1.0-beta.13` (tam sürüm) | Kullanıcının seçimi. npm paketi yok, kod repoya kopyalanır. Ayrıntı: `docs/spikes/liquid-glass.md` |
| Sunucu durumu | TanStack Query | Önbellek, yeniden deneme, yükleniyor/hata durumları |
| Arayüz durumu | Zustand | Kenar menüsü, seçili model gibi küçük ve kalıcı durumlar |
| Yönlendirme | React Router | Derin bağlantı (`/chat/:id`, `/documents/:id`) |
| Markdown | react-markdown + remark-gfm | Cevaplardaki liste ve tabloları göstermek için |
| İkonlar / font | lucide-react · @fontsource-variable/inter (yerel) | İnternetsiz çalışır, Türkçe karakterler tam |
| Kalite (Py) | ruff (lint + format), mypy, pytest, pytest-cov | – |
| Kalite (TS) | ESLint, Prettier, Vitest, Testing Library, `tsc --noEmit` | – |
| Paket yöneticisi | npm (Node ile gelir) | Ek araç yok |

### 4.3 Hedef klasör yapısı (Faz 9 sonunda)

```
C:\Bitirmeprojesi
├── AGENTS.md · CLAUDE.md          # AI ajanları için kurallar (CLAUDE.md → AGENTS.md)
├── README.md · Baslat.bat         # Baslat.bat: masaüstü kısayolunun hedefi, adı değişmez
├── .editorconfig · .gitattributes · .gitignore · .env.example
├── docs/
│   ├── PLAN.md · ILERLEME.md · ARCHITECTURE.md · RESULTS.md · Demo_Senaryosu.md
│   ├── spikes/                    # teknik keşif notları (bilge.md, liquid-glass.md)
│   ├── walkthrough/               # Hasan için faz faz kod anlatımı (Türkçe)
│   ├── adr/                       # ayrıntı gerektiren kararlar (gerekirse)
│   └── archive/v1/                # eski Notlar klasörü (F9)
├── backend/
│   ├── pyproject.toml · requirements.lock
│   ├── app/
│   │   ├── main.py                # uygulama fabrikası, statik frontend sunumu
│   │   ├── cli.py                 # reindex, migrate-v1 komutları
│   │   ├── core/                  # config.py, errors.py, logging.py
│   │   ├── api/
│   │   │   ├── deps.py
│   │   │   ├── routes/            # health, models, documents, jobs, search, conversations, chat
│   │   │   └── schemas/           # Pydantic istek/yanıt modelleri
│   │   ├── services/              # ingestion.py, chat.py, search.py: iş akışları (API ile RAG arası)
│   │   ├── rag/                   # çatıdan bağımsız RAG çekirdeği
│   │   │   ├── ingestion/         # loader, cleaner, chunker, fingerprint
│   │   │   ├── embedding/         # embedder
│   │   │   ├── retrieval/         # dense, lexical, fusion, retriever
│   │   │   ├── query/             # followup
│   │   │   ├── prompting/         # builder, context, templates/*.md
│   │   │   └── generation/        # postprocess (yok tespiti, atıflar)
│   │   ├── llm/                   # base, ollama_provider, llamacpp_provider, process, manager, registry
│   │   └── storage/               # db, models (ORM), repositories/, vector_store, file_store
│   └── tests/                     # unit/, integration/, api/, conftest.py
├── frontend/
│   ├── package.json · vite.config.ts · tsconfig.json · components.json · index.html
│   └── src/
│       ├── app/                   # App.tsx, router, providers, global.css
│       ├── components/
│       │   ├── liquid-glass/      # SATICI KODU: shadcn ile kopyalandı, düzenlenmez
│       │   ├── ui/                # cam sarmalayıcıları ve temel bileşenler (uygulama sadece bunları kullanır)
│       │   └── layout/            # AppShell, Sidebar, Topbar
│       ├── features/              # özellik başına: components/, hooks/, api.ts, types.ts
│       │   ├── chat/ · conversations/ · documents/ · lab/ · models/
│       ├── hooks/                 # useScrollDirection, useHotkey, useLocalStorage
│       ├── lib/                   # api istemcisi, sse, format, strings.ts (Türkçe metinler)
│       ├── styles/tokens.css
│       ├── assets/brand/          # logo, kampüs fotoğrafı
│       └── types/api.gen.ts       # OpenAPI'den üretilir, elle yazılmaz
├── eval/
│   ├── datasets/                  # test setleri, documents/, edge_cases/
│   ├── runners/                   # retrieval.py, generation.py, followup.py
│   ├── results/                   # experiments.csv, runs/, v1/
│   └── README.md
├── scripts/                       # start.ps1, check.ps1, dev-backend.ps1, dev-frontend.ps1, backup-data.ps1
└── data/                          # ÇALIŞMA VERİSİ (git dışı): app.db, chroma/, documents/, logs/
```

**Yapı ilkesi:** Backend **katmanlı** (api → services → rag/llm/storage; bağımlılık yalnızca içe doğru, `rag/` FastAPI'yi bilmez). Frontend **özellik öncelikli** (feature-first): bir özelliğin bileşeni, hook'u ve API çağrısı aynı klasörde durur. Ortak parçalar `components/ui`, `hooks` ve `lib` altındadır.

### 4.4 Model kayıt defteri (3 model)

| id | Arayüzde | Sağlayıcı | Tür | İstem ailesi | Kaynak |
|---|---|---|---|---|---|
| `ministral-3b` | Ministral 3B · hızlı | Ollama | Instruct (sohbet) | `chat` | `ministral-3:3b` |
| `ministral-8b` (varsayılan, F14) | Ministral 8B · daha doğru | llama.cpp `llama-server` (GGUF yoksa Ollama) | Instruct (sohbet) | `chat` | `.env`: `ADA_MINISTRAL_8B_MODEL_PATH` ya da `ministral-3:8b` |
| `bilge-9b` | BİLGE 9B · TÜBİTAK (deneysel) | llama.cpp `llama-server` | **Base** (sohbet şablonu yok) | `base` (completion) | `.env`: `BILGE_MODEL_PATH`, `LLAMA_SERVER_PATH` |
| `embeddinggemma` | (arayüzde görünmez) | Ollama | Embedding | – | `embeddinggemma` |

**BİLGE hakkında bilinenler** (GGUF başlığından, 12 Aralık): mimari `qwen3`, 9,0B parametre, IQ4_XS (dosya 5,0 GB), bağlam 40.960, tokenizer ön işleyicisi `bilge`. Bu ön işleyiciyi standart llama.cpp/Ollama tanımaz, bu yüzden `C:\AI\llama-bilge` özel derlemesi şarttır. **`chat_template` yok**, yani model Base. GGUF'un önerdiği örnekleme: temp 0,6, top_p 0,9, repeat 1,1. Lisans `bilge-community-1.0`. Kullanıcının ölçümü: ~20,1 token/sn. Sonuç: BİLGE'ye sohbet mesajı değil, **few-shot completion istemi** verilir ve durdurma dizgileriyle (stop) kesilir (§5.2).

**VRAM politikası (RTX 4050, 6 GB):**
- V1. GPU'da aynı anda en fazla **bir** üretim modeli bulunur.
- V2. BİLGE seçilince Ollama sohbet modelleri boşaltılır (`keep_alive: 0`), ardından llama-server başlatılır ve `/health` "hazır" diyene kadar arayüze "BİLGE yükleniyor" durumu gider.
- V3. Ollama modeline dönülünce llama-server durdurulur.
- V4. BİLGE etkinken `embeddinggemma` GPU'ya sığmıyorsa CPU'da çalışır (Ollama `num_gpu: 0`). Karar F0.6 ölçümüne göre verilir.
- V5. (F14.2) Yeniden sıralayıcı (`bge-reranker-v2-m3`, ~0,6 GB) Ministral modellerinin yanında ikinci bir llama-server olarak durur; BİLGE yüklenirken kapanır (sığmaz), arama o sırada sıralayıcısız yapılır. 8B bağlamı 8192 ile sınırlıdır: 10240'ta bellek taşıyor ve istem okuma 2000 → 550 token/sn'ye düşüyor. Embedding bu yüzden CPU'da çalışır.
- V6. llama-server bayrakları (`-c`, `-ngl`, flash-attention, KV önbellek türü) F0.6'da ölçülerek seçilir ve `.env`/ayarlara yazılır.

### 4.5 Veri modeli (SQLite)

| Tablo | Alanlar (özet) |
|---|---|
| `documents` | id (= parmak izi), filename, size_bytes, page_count, chunk_count, char_count, status (`processing`/`ready`/`failed`/`no_text`), index_version, created_at |
| `ingestion_jobs` | id, document_id, filename, status, progress (0–1), message, created_at, finished_at |
| `conversations` | id, title, scope (seçili doküman id'leri, JSON), model_id, created_at, updated_at |
| `messages` | id, conversation_id, role, content, status (`answered`/`not_found`/`stopped`/`error`), model_id, prompt_version, search_query, sources (JSON: n, document_id, filename, page, chunk_id, score, text), metrics (JSON), created_at |
| `query_logs` | message_id, tam bağlam metni, istem, ayarlar, süreler, token'lar (v1 `kayit.csv`'nin yerine; CSV olarak dışa aktarılabilir) |
| `meta` | key, value: `schema_version`, `index_version` |

`index_version` = (parçalayıcı + embedding modeli + önek ayarı) özeti. Uyuşmazlık olursa uygulama uyarı verir ve `reindex` komutunu önerir. Bu, v1'deki "embedding değişirse kütüphaneyi elle sil" adımının yerine geçer.

### 4.6 API sözleşmesi (özet)

| Metot ve yol | İş |
|---|---|
| `GET /api/health` | Ollama, llama-server, veritabanı durumu |
| `GET /api/models` · `POST /api/models/{id}/activate` | 3 modelin uygunluğu ve durumu (`ready`/`loading`/`offline`/`missing`), etkinleştirme |
| `GET /api/documents` · `POST /api/documents` (multipart, çoklu) | Liste · yükleme (her dosya için bir iş döner) |
| `GET/DELETE /api/documents/{id}` · `…/pages` · `…/chunks` · `…/file` | Ayrıntı, silme, sayfa metinleri, parçalar, PDF dosyası (önizleme için) |
| `GET /api/jobs/{id}/events` (SSE) | Yükleme ilerlemesi |
| `POST /api/search` | Laboratuvar: sıralar, skorlar, modele gidecek parçalar, istem önizlemesi |
| `GET/POST /api/conversations` · `GET/PATCH/DELETE /api/conversations/{id}` · `…/export` | Sohbet CRUD, yeniden adlandırma, kapsam, .md dışa aktarım |
| `POST /api/conversations/{id}/messages` (SSE) | Soru gönder, cevabı akış olarak al |
| `GET /api/logs/export.csv` | Sorgu kaydı (Excel uyumlu: `;`, utf-8-sig) |

**Sohbet akışının SSE olayları:** `status` (ör. model yükleniyor) → `meta` (arama metni, kaynaklar, model, istem sürümü) → `token`… → `done` (mesaj id, durum, kullanılan atıflar, ölçümler: retrieval_ms, ttft_ms, total_ms, token'lar) ya da `error` (kod, Türkçe mesaj). İstemci bağlantıyı kesince üretim durur ve mesaj `stopped` olarak kaydedilir.

**Hata yanıtı:** `{ "code": "PDF_ENCRYPTED", "message": "<Türkçe, kullanıcıya>", "detail": "<teknik>" }`.

### 4.7 Bir sorunun yolculuğu

> İlk tasarım. Faz 14'ten sonraki güncel hâli: [ARCHITECTURE.md → Bir sorunun yolculuğu](ARCHITECTURE.md).

1. Arayüz `POST …/messages` gönderir: `{content, model_id, temperature, scope}`.
2. `ChatService` kullanıcı mesajını kaydeder ve son 3 soru-cevabı (geçmiş penceresi) alır.
3. Kapsam boşsa genel sohbet istemi (`general_chat@v1`) kullanılır ve 7. adıma geçilir.
4. `followup.condense()` gerekirse önceki sorularla birleşik arama metnini üretir.
5. `Retriever.search()` kapsamdaki dokümanlarda arar, bağlam kurucu numaralı kaynakları token bütçesine sığdırır. `meta` olayı gönderilir.
6. Modelin istem ailesine göre şablon seçilir: `chat` (mesaj listesi) ya da `base` (completion metni).
7. `ModelManager.ensure_ready()` çalışır (gerekiyorsa `status` olayı), ardından `provider.stream()` ile `token` olayları akar.
8. `postprocess`: "yok" tespiti, atıf ayrıştırma, durum. Mesaj ve `query_log` kaydedilir, `done` olayı gönderilir.

---

## 5. RAG v2 tasarımı

### 5.1 Hattın aşamaları

| Aşama | v1 | v2 başlangıcı (v1 ile eşdeğer) | v2 adayları (deneyle karar) |
|---|---|---|---|
| Okuma | PyMuPDF `get_text` | aynı | pymupdf4llm (başlık/tablo korunur) |
| Temizlik | yok | Unicode NFC, boşluk, satır sonu tireleri | Tekrarlanan üst/alt bilgiyi atma |
| Parçalama | Recursive 500/50 | aynı | Cümle ve "MADDE" farkındalıklı bölme, komşu parça birleştirme |
| Embedding | embeddinggemma, öneksiz | aynı | Görev önekleri (sorgu ↔ doküman) |
| Arama | Dense, k=4 | aynı | BM25 + RRF hibrit, MMR, skor eşiği, k |
| Devam sorusu | Kelime listesi + birleştirme | aynı | Genişletilmiş liste + "kısa soru" kuralı; 8B ile yeniden yazma (isteğe bağlı) |
| Bağlam | `[Sayfa N]` | aynı (`rag_chat@v1`) | Numaralı kaynak + dosya adı + sayfa + token bütçesi |
| İstem | 4 satırlık sistem + kullanıcı mesajında kurallar | aynı | `rag_chat@v2` (aşağıda), BİLGE için `rag_base@v1` |
| Son işlem | Alt dizgi araması | Normalize edilmiş "yok" tespiti | Atıf ayrıştırma, cevap durumu |

**Güncel hat (Faz 14, K-44/K-45):** temizlik `basic` → parçalama `article` 1200/100 → önekli embedding (CPU) → dense 40 + BM25 40 → RRF ile 50 aday → `bge-reranker-v2-m3` → birim ve belge düzeltmesi → belge belge gruplanmış bağlam (en çok 9500 karakter) → `rag_chat@v4` + çıktı dilbilgisi → hesap ve alıntı denetimi → atıf ve durum (3B ve BİLGE kendi istemleriyle: K-47).

**Kural:** Önce v1 eşdeğerliği kanıtlanır (F2.4), sonra her deney **tek bir değişiklik** yapar. Kalite kapısını geçmeyen değişiklik varsayılan olmaz.

### 5.2 İstem sistemi

- Şablonlar `backend/app/rag/prompting/templates/` altında, ön bilgili (front-matter: `id`, `version`, `family: chat|base`) Markdown dosyalarıdır. Kodda istem metni yazılmaz.
- Her cevap hangi istem sürümüyle üretildiğini kaydeder (`messages.prompt_version`).
- v1 dersi: "önce bul" kuralı 3B'yi kötüleştirdi, uzun istem küçük modele zarar verebilir. Bu yüzden `rag_chat@v2` **parça parça** denenir: v2a (yapı + numaralı kaynaklar) → v2b (+ atıf kuralı) → v2c (+ sayı ve olumsuzluk kuralları).

**`rag_chat@v2` taslağı (sistem mesajı):**
```
Sen "Akıllı Doküman Analizi" adlı bir doküman asistanısın. Kullanıcının sorusunu
YALNIZCA sana verilen kaynaklara dayanarak, doğal ve düzgün Türkçeyle cevaplarsın.

Kurallar:
1. Sadece <kaynaklar> içindeki bilgiyi kullan; kendi genel bilgini ekleme.
2. Cevap kaynaklarda açıkça ya da farklı kelimelerle geçiyorsa kısa ve doğrudan yaz.
   İlk cümle soruyu doğrudan cevaplasın.
3. Kullandığın bilginin sonuna kaynak numarasını köşeli parantezle ekle: [1] ya da [1][3].
4. Sayı, süre, oran ve tarihleri kaynaktaki gibi aynen aktar; hesap ya da tahmin yapma.
5. "değildir", "zorunlu değil", "hariç" gibi olumsuz ve istisna ifadelerine dikkat et;
   anlamı tersine çevirme.
6. Hiçbir kaynak soruyu cevaplamıyorsa yalnızca şu cümleyi yaz: Bu bilgi dokümanda yok.
```
**Kullanıcı mesajı:**
```
<kaynaklar>
[1] isg_kanunu_6331.pdf · sayfa 3
…parça metni…

[2] deneme.pdf · sayfa 2
…parça metni…
</kaynaklar>

Soru: {soru}
```

**`rag_base@v1` taslağı (BİLGE, completion):**
```
Aşağıda dokümanlardan alınmış kaynaklar ve bu kaynaklara göre cevaplanmış sorular var.
Cevaplar kısa, doğru ve yalnızca kaynaklara dayalıdır. Kaynaklarda cevap yoksa cevap
"Bu bilgi dokümanda yok." olur.

### Kaynaklar
[1] ornek.pdf · sayfa 1
<konu dışı, nötr örnek metin>
### Soru
<örnek soru>
### Cevap
<kısa cevap> [1]

### Kaynaklar
[1] ornek.pdf · sayfa 4
<başka nötr metin>
### Soru
<metinde olmayan bir şey>
### Cevap
Bu bilgi dokümanda yok.

### Kaynaklar
{kaynaklar}
### Soru
{soru}
### Cevap
```
> **F0.6 güncellemesi:** Yukarıdaki ilk taslak (Şablon A) ölçümde başarısız oldu: 8 sorunun 6'sında durmadı ve kaynak uydurdu, 4 yanlış "yok" verdi. Geçerli taslak [`docs/spikes/bilge.md`](spikes/bilge.md) içindeki **Şablon B**: 3 örnek ("yok" önce), örnek başına 3 kaynak, cevap 1. kaynakta değil. Durdurma `["\n\n", "\n[", "###"]`, `n_predict` 160, ölçümde sıcaklık 0 + sabit seed. 8/8 durdu, 0,7–2,4 sn.

Few-shot örnekleri test setinden **alınmaz** (sızıntı olmasın). v1'deki "Ankara'nın nüfusu" karışması gibi örnekten içeriğe kayma ayrıca ölçülür. Base model "yok" cümlesini her zaman birebir yazmıyor ("…cevaplanmamıştır"); "yok" tespiti kalıp tabanlıdır (F3.5).

`general_chat@v1`: Doküman seçili değilken kullanılan kısa sistem talimatı (v1 `SISTEM_TALIMATI`). BİLGE için `Soru: … / Cevap:` biçimli completion sürümü vardır.

### 5.3 Devam soruları
v1'deki birleştirme yöntemi varsayılan kalır (ölçümde en iyi, model çağrısı yok). Eklenecekler: bağlantı kelimesi listesinin genişletilmesi ("ya", "hani", "onunla"…) ve "kısa soru" kuralı: önceki tur doküman sorusuysa, ≤ 3 kelimelik soru devam sorusu sayılır. Başarı devam setinde arama düzeyinde ve cevap düzeyinde ölçülür. Modelle yeniden yazma sadece deney olarak durur.

### 5.4 Değerlendirme yöntemi ve kalite kapısı
- **Tek kod yolu:** `eval/runners/*` doğrudan `backend/app` paketini içe aktarır. Ölçülen hat, kullanıcının kullandığı hattın kendisidir.
- **Arama:** Recall@1/2/4/6/8 (kanıt ifadesini içeren parça kaçıncı sırada) ve MRR, kategori kırılımıyla.
- **Üretim:** Her soru için otomatik etiketler üretilir: doğru "yok", yanlış "yok", beklenen cevapla kelime örtüşmesi (F1), sayı eşleşmesi, atıf geçerliliği. Son puan elle verilir (0/1/2, v1 ile karşılaştırılabilir). İsteğe bağlı olarak 8B ikinci puanlayıcı olur ve insanla uyumu (Cohen κ) raporlanır; bu, v1'deki "tek puanlayıcı" sınırlılığını azaltır.
- **Kapı kuralları** (üretim kapısının Faz 14'ten beri geçerli, model model bakılan hâli K-47'de)**:** Arama değişikliği Recall@4'ü 0,01'den fazla düşüremez. İstem değişikliği 3B üretim puanını düşüremez. "Yok" soruları her zaman 6/6 olmalı. Sıcaklık 0'da ±2 puan gürültü kabul edilir (v1'de tekrar ölçümünde 59/63 cevap aynı çıktı).
- **Kayıt:** Her deney `eval/results/experiments.csv`'ye bir satır olarak yazılır (etiket, ayarlar, index_version, prompt_version, metrikler, tarih). Soru soru sonuçlar `eval/results/runs/<etiket>.csv`'ye gider.

---

## 6. UX/UI tasarımı

### 6.1 Bilgi mimarisi
Ana gezinme (Topbar): **Sohbet · Dokümanlar · Laboratuvar**.
- Sohbet: ürünün kendisi.
- Dokümanlar: kütüphane ve doküman ayrıntısı. v1'deki "PDF Metni" ve "Parçalar", ayrıntı sayfasının alt sekmeleri olur: Önizleme · Metin · Parçalar.
- Laboratuvar: v1'deki "Arama Denemesi" + skorlar + istem önizlemesi + değerlendirme tabloları (jüriye iç işleyişi göstermek için).

Rotalar: `/chat/:id?`, `/documents/:id?`, `/lab`.

### 6.2 Yerleşim

```
┌─────────────┐  ┌──────────────────────────────────────────────────┐
│ [logo] ADA  │  │   ( Sohbet | Dokümanlar | Laboratuvar )   ● 3B   │ ← Topbar: yüzen cam kapsül
│ + Yeni      │  └──────────────────────────────────────────────────┘
│ 🔍 Ara      │                      ┌────────────────────────────┐
│ SOHBETLER   │                      │  kullanıcı balonu           │
│  Bugün      │  ┌─────────────────────────────────────┐            │
│  · İSG risk │  │ asistan cevabı … [1] [2]            │            │
│  Dün        │  │ ▸ Kullanılan parçalar · ⧉ · ↻       │            │
│ KÜTÜPHANE   │  └─────────────────────────────────────┘            │
│ ☑ isg.pdf   │                                                     │
│ ☑ deneme    │  ┌──────────────────────────────────────────────┐   │
│ + PDF ekle  │  │ 📎  Sorunu yaz…      [2 doküman ▾]     ➤ / ⏹ │   │ ← Composer: cam
│ Model ▾ ●   │  └──────────────────────────────────────────────┘   │
│ Sıcaklık ── │                                  Made By Hasan PÖL
└─────────────┘
```
Arka plan: kampüs fotoğrafı (WebP/AVIF, bulanık, karartılmış). Cam yüzeyler bu fotoğrafı kırarak gösterir.

### 6.3 Topbar: kabul ölçütleri
Uygulama: `useScrollDirection(scrollRef, { hideAfter: 24, showAfter: 4 })` hook'u (requestAnimationFrame ile seyreltilmiş) ve `data-hidden` özniteliği + CSS `transform`.

- **T1** Kaydırma kapsayıcısı en üstteyken (≤ 8 px) topbar her zaman görünür.
- **T2** Aşağı kaydırmada birikimli 24 px aşılınca topbar yukarı kayarak gizlenir (`translateY`, 200 ms).
- **T3** Yukarı kaydırmanın **ilk hareketinde** (≥ 4 px) topbar hemen görünür; en üste dönmeyi beklemez.
- **T4** Topbar içerikte yer kaplamaz; gizlenip görünürken içerik zıplamaz (layout shift = 0).
- **T5** Topbar'a klavyeyle odak gelirse (Tab) gizliyse görünür olur.
- **T6** Her sayfanın kendi kaydırma kapsayıcısı vardır, hook ona bağlanır. Sekmeler arası geçişte kaydırma konumu korunur.
- **T7** `prefers-reduced-motion` açıksa animasyon yapılmaz, anında gizlenir/gösterilir.
- **T8** Cevap akarken yapılan otomatik alta kaydırma topbar'ı gizlemez; programatik kaydırma kullanıcı kaydırması sayılmaz.

### 6.4 Sidebar: kabul ölçütleri
- **S1** Yüzen cam panel: kenarlardan 12 px boşluk, 24 px köşe yarıçapı, arkadaki fotoğrafı kırarak gösterir.
- **S2** Genişletilmiş 288 px ↔ ray (rail) 72 px. Geçiş 240 ms ve yalnızca transform/opacity/grid ile yapılır (layout thrash yok). Metinler solarak kaybolur, ikonlar kalır; rayda üzerine gelince ipucu (tooltip) çıkar.
- **S3** Kısayol `Ctrl+B`; açık/kapalı durumu `localStorage`'da saklanır.
- **S4** 768 px'in altında çekmece (drawer) olur, arkası kararır. `Esc` ve dışarı tıklama kapatır, açıkken odak içeride kalır (focus trap).
- **S5** Bölümler: marka · "Yeni sohbet" (birincil, yeşil `tinted` cam düğme) · sohbet arama · Sohbetler (Bugün / Dün / Son 7 gün / Daha eski) · Kütüphane (kapsam kutucukları, "x sayfa · y parça", durum, "+ PDF ekle") · alt kısım: model seçici (**Ministral 3B · Ministral 8B · BİLGE 9B**, her birinin yanında durum noktası: hazır / yükleniyor / kapalı / kurulu değil), sıcaklık.
- **S6** Sohbet satırı tek tıkla açılır. Üzerine gelince ⋯ menüsü: yeniden adlandır, indir, sil (onay diyaloğuyla). Açık sohbet vurgulanır.
- **S7** Kütüphane satırı: kapsam kutucuğu düz CSS'tir (WebGL değil, bkz. G2). Uzun ad kısaltılır, tam ad ipucunda görünür. İşlenen doküman ilerleme halkası gösterir.
- **S8** Listeler panelin içinde kayar; marka ve alt bölüm sabit kalır. Tüm öğeler klavyeyle erişilebilir, odak halkası görünür.

### 6.5 Sohbet deneyimi
- Akış sırasında **Durdur**. Cevapta **Kopyala**, **Yeniden üret**, **Kullanılan parçalar** (arama metni, skorlar, dosya/sayfa).
- Atıf rozetleri `[1]`: üzerine gelince alıntı, tıklayınca dokümanın ilgili sayfası açılır.
- "Dokümanda yok" cevabı ayrı stille gösterilir ve öneri sunar: "Kapsamı genişlet ya da soruyu farklı sor".
- Akıllı otomatik kaydırma: kullanıcı yukarı kaydırdıysa aşağı çekilmez, "↓ En sona git" düğmesi çıkar.
- Composer: Enter gönderir, Shift+Enter yeni satır. PDF sürükle-bırakla eklenir ve ilerleme rozeti gösterir. Kapsam rozeti ("2 doküman içinde") her sohbete ayrı kaydedilir.
- Model durumu görünürdür: "BİLGE yükleniyor…" (ilerleme göstergesiyle), "Ollama kapalı" bandı.
- Boş durumda yalnız karşılama yazısı (kütüphane boşsa bırakma alanı) vardır, ekran kaymaz (F15.2). Yazı kutusu mesajların kaydırma kutusunun dışındadır (F15.1); kanıt varsayılan kapalıdır (F15.4). Hatalar kırmızı kutu değil, açıklayıcı bant ya da toast ile gösterilir.

### 6.6 liquid-glass kullanım kuralları
- **G1** Cam yalnızca "krom" yüzeylerde kullanılır: Sidebar, Topbar, Composer, Dialog, Popover, Toast, Dropdown. Mesaj balonları, liste satırları ve doküman metni cam değildir, yarı saydam CSS zemin kullanır (performans ve okunabilirlik).
- **G2** WebGL bağlam bütçesi: Cam yüzeylerin hepsi tek paylaşılan bağlamla çizilir. Slider, Switch ve Checkbox ise ayrı bir çizici kullanır ve büyük ihtimalle kontrol başına bir bağlam açar (F0.7; kesin sayı F5.2'de ölçülecek). Tarayıcılar aynı anda açık bağlam sayısını sınırlar. Bu bileşenler **listelerde kullanılmaz**, yalnızca tekil ayarlarda kullanılır. Sayfa başına en fazla 4 ayrı bağlam (F5.2'de sayılarak doğrulanır).
- **G3** `src/components/liquid-glass/` satıcı kodudur ve düzenlenmez (kütüphanenin kuralı: "props ve class ile özelleştir, motoru düzenleme"). Uygulama bu bileşenleri `components/ui/` sarmalayıcıları üzerinden kullanır; kütüphane değişirse tek yerden değiştirilir.
- **G4** WebGL2 yoksa bileşenler düz CSS görünümüne düşer. Tasarım bu durumda da okunur olmalıdır (WebGL kapatılarak test edilir).
- **G5** Cam üzerindeki metin kontrastı WCAG AA'yı (4,5:1) sağlar; gerekirse `material="tinted"` kullanılır.

### 6.7 Tasarım belirteçleri (tokens)
- Renk (K-53): marka `#8F4512` (bakır) ve 50–900 tonları; koyu sıcak zemin; yarı saydam yüzeyler `rgba(…, .55–.75)`; durum renkleri (başarı, uyarı, hata, bilgi).
- Yarıçap 12 / 16 / 24 px. Boşluk 4 px ızgarası. Hareket 150 / 200 / 240 ms. Z katmanları: arka plan < içerik < topbar < sidebar < composer < popover < dialog < toast.
- Font: Inter Variable (yerel, `@fontsource-variable/inter`). Rakamlar tabular.
- Kimlik: sekme başlığı "Hasan PÖL 2023238064 BİTİRME ÖDEVİ", sayfa adı "Akıllı Doküman Analizi", sağ altta "Made By Hasan PÖL".

### 6.8 Erişilebilirlik
Tam klavye kullanımı, görünür odak halkaları, ikon düğmelerde `aria-label`, akan cevap için `aria-live="polite"`, AA kontrast, `prefers-reduced-motion` desteği.

---

## 7. Mühendislik standartları

### 7.1 Git
- Çalışma `main` dalında yapılır. v1 `v1-streamlit` etiketiyle korunur. Faz sonlarında `v2-faz<N>` etiketi, en sonda `v2.0.0` atılır.
- Her adım bir commit: `F<faz>.<adım>: <Türkçe kısa özet>`. ILERLEME değişikliği aynı commit'e girer.
- Yarıda kalan iş `F<faz>.<adım> [yarım]: …` olarak commit'lenir ve ILERLEME'de nerede kalındığı yazılır.
- Geçmiş yeniden yazılmaz (force push, `rebase -i`, `--amend` yok). Silinen dosyalar geçmişte kalır.

### 7.2 Tamamlanma tanımı (Definition of Done)
**Adım için:** Kod ve testler yazıldı; kontroller yeşil (F0.5'ten sonra `scripts/check.ps1`); adımın kabul ölçütü doğrulandı ve kanıtı (komut, sayı) ILERLEME günlüğüne yazıldı; commit atıldı.
**Faz için:** Tüm adımlar ✅; fazın kabul ölçütleri sağlandı; RAG'a dokunulduysa değerlendirme kapısı geçti; legacy uygulama hâlâ açılıyor (F9'a kadar); `docs/walkthrough/faz<N>.md` yazıldı; etiket atıldı; kullanıcıya rapor verildi.

### 7.3 Test stratejisi
| Seviye | Ne | Araç |
|---|---|---|
| Birim | Saf fonksiyonlar: chunker, followup, istem kurma, son işlem, atıf ayrıştırma, `useScrollDirection` | pytest, Vitest |
| Entegrasyon | Depolama (geçici klasör), Chroma, sahte LLM sağlayıcı. Ollama gerektirenler `@pytest.mark.ollama`, BİLGE gerektirenler `@pytest.mark.bilge` ile işaretlenir; servis yoksa atlanır | pytest |
| API | Uç noktalar, SSE, hata kodları | FastAPI TestClient |
| Bileşen | Sidebar, Topbar, mesaj, composer | Vitest + Testing Library |
| Değerlendirme | Kalite kapıları (birim test değildir, ayrı çalıştırılır) | `eval/runners` |
| Uçtan uca | Demo senaryosu (elle kontrol listesi; Playwright isteğe bağlı) | – |

Testler **asla** gerçek `data/` klasörüne yazmaz: `ADA_DATA_DIR` geçici bir klasöre yönlendirilir.

### 7.4 Kod stili ve adlandırma
- **Kod adları İngilizce**; docstring, yorum, arayüz metni ve belgeler **Türkçe** (Hasan kodu anlatabilsin).
- Python: ruff (lint + format), sınırlarda Pydantic, her yerde tip ipucu, mypy. Bir modül tek sorumluluk taşır, yaklaşık 300 satırı geçmez.
- TypeScript: strict, `any` yok, ESLint + Prettier. Bileşenler `PascalCase.tsx`, hook'lar `useX.ts`. Arayüz metinleri `lib/strings.ts` içinde toplanır.
- "Zekice" soyutlama yapılmaz: her katman bir cümleyle anlatılabilmeli.

### 7.5 Bağımlılık politikası
Yeni bağımlılık gerekçesiyle §11'e yazılır. Python için `pyproject.toml` (doğrudan bağımlılıklar) + `requirements.lock`; frontend için `package-lock.json` commit'lenir. liquid-glass ve UI SDK sürümleri **tam sabitlenir** (beta).

### 7.6 Komutlar (hedef)
| İş | Komut (PowerShell, proje kökünde) |
|---|---|
| Backend ortamı | `py -3.13 -m venv backend\.venv` · `backend\.venv\Scripts\pip install -e "backend[dev]"` |
| Backend (geliştirme) | `scripts\dev-backend.ps1` (uvicorn, otomatik yeniden yükleme, port 8000) |
| Frontend (geliştirme) | `scripts\dev-frontend.ps1` (Vite, port 5173, `/api` → 8000) |
| Tüm kontroller | `scripts\check.ps1` (ruff, mypy, pytest, eslint, tsc, vitest, build) |
| Arama değerlendirmesi | `backend\.venv\Scripts\python -m eval.runners.retrieval --label <ad>` |
| Üretim değerlendirmesi | `backend\.venv\Scripts\python -m eval.runners.generation --label <ad> --model ministral-3b` |
| Son kullanıcı | `Baslat.bat` (masaüstü kısayolu) |

---

## 8. Fazlar

Süre birimi: **oturum** (bir ajan oturumu ≈ 1–3 saat odaklı çalışma). Toplam tahmin ≈ 17–19 oturum (Faz 10 ile ≈ 20–22).

### Faz 0: Zemin, araçlar ve teknik keşif (1 oturum)
**Amaç:** v1'i dondurmak, repoyu temizlemek, araçları kurmak ve iki büyük riski (BİLGE'nin VRAM'e sığması, liquid-glass API'si) kod yazmadan önce ölçmek.

| Adım | İş | Kabul |
|---|---|---|
| F0.1 | Plan belgelerini (PLAN, ILERLEME, AGENTS, CLAUDE) commit et. `v1-streamlit` etiketini `37fbb8f`'a koy. Kökteki kopya `Proje_Durumu_2026-12-10.md`'yi (Notlar'dakiyle birebir aynı) ve `Veri/yedek_faz6/`'yı sil. `Veri/sonuclar_faz5_once.csv`'yi commit et | `git tag` listesinde etiket var, `git status` temiz |
| F0.2 | Repo hijyeni: `.gitattributes` (kod LF, `.bat/.ps1` CRLF, ikili dosyalar işaretli), `.editorconfig`, `.gitignore` (node_modules, dist, data/, .env, backend/.venv, önbellekler). Ayrı bir commit'te `git add --renormalize .` | Renormalize sonrası `git status` temiz |
| F0.3 | Node.js LTS kur: `winget install OpenJS.NodeJS.LTS` ("Faz 0'a başla" komutu bu kurulumu onaylar) | `node -v` ≥ 22, `npm -v` çalışıyor |
| F0.4 | İskelet: `backend/`, `frontend/`, `eval/`, `scripts/`, `docs/{spikes,walkthrough,adr}`. Her klasöre amacını anlatan kısa bir README | Ağaç §4.3 ile uyumlu |
| F0.5 | Python v2 ortamı: `backend/pyproject.toml` (doğrudan bağımlılıklar + `[dev]`: pytest, pytest-cov, ruff, mypy), `backend\.venv` (3.13), editable kurulum, `requirements.lock`, ruff/mypy/pytest ayarları, `scripts/check.ps1` | `scripts\check.ps1` yeşil (boş test seti) |
| F0.6 | **Spike: BİLGE.** llama-server'ı BİLGE ile başlat. Yükleme süresini, VRAM'i (`nvidia-smi`), ilk token süresini ve t/s'yi ~1.000 token'lık bir RAG istemiyle ölç. `embeddinggemma` aynı anda GPU'da mı CPU'da mı çalışmalı, ölç. 3 test sorusunu `rag_base` taslağıyla dene ve durdurma dizgilerini doğrula. Bayrakları seç, lisansı oku. Sonuçları `docs/spikes/bilge.md`'ye yaz. Sunucuyu kapat | Ölçülmüş sayılar ve seçilmiş bayraklar belgede; V4 kararı verildi |
| F0.7 | **Spike: liquid-glass.** Kullanılacak bileşenlerin (Button, Tabs, Card, Input, Select, Dialog, Toast, Dropdown Menu, Popover, Search, Slider, Switch, Checkbox, Badge, Accordion) belge sayfalarını oku. Prop'ları, WebGL bağlam maliyetini, shadcn ve UI SDK sürümlerini `docs/spikes/liquid-glass.md`'ye yaz | Bileşen başına prop tablosu ve sürüm sabitleri belgede |
| F0.8 | Kapanış: `check.ps1` yeşil, legacy `Baslat.bat` hâlâ açılıyor (HTTP 200), ILERLEME güncel, etiket `v2-faz0` | Faz kabulü |

**Faz kabul:** v1 etiketi var; Node ve backend ortamı çalışıyor; iki spike belgesi ölçülmüş sayılarla yazıldı; legacy uygulama bozulmadı.
**Risk:** BİLGE + embedding 6 GB'a sığmazsa → V4 (embedding CPU'da) ya da KV önbelleğini q8 yapma ya da kısmi GPU katmanı.

### Faz 1: Backend çekirdeği ve doküman işleme (2 oturum)
**Amaç:** v1'in doküman işleme davranışını temiz katmanlarla ve testlerle yeniden kurmak.

| Adım | İş | Kabul |
|---|---|---|
| F1.1 | `core/config.py`: pydantic-settings, `.env.example` (`BILGE_MODEL_PATH`, `LLAMA_SERVER_PATH`, `OLLAMA_HOST`, `ADA_DATA_DIR`…). Tüm yollar proje köküne göre mutlak | Başka bir klasörden çalıştırınca da doğru `data/`'yı buluyor (test) |
| F1.2 | `core/errors.py` (kod + Türkçe mesaj + ayrıntı; v1'deki tüm mesajlar taşınır), `core/logging.py` | Hata sınıfı başına birim testi |
| F1.3 | `rag/ingestion/`: loader (bozuk / şifreli / metinsiz ayrımı), cleaner, chunker (`v1` stratejisi: 500/50 birebir; strateji arayüzü F2 deneyleri için), fingerprint (v1 ile aynı) | deneme.pdf → 18, isg → 168 parça |
| F1.4 | `storage/`: SQLite + SQLAlchemy şeması (§4.5), dosya deposu, Chroma adaptörü (doğrudan chromadb, mesafe türü açık, **telemetri kapalı**, paketli ekleme, geri alma) | Entegrasyon testleri geçici klasörde geçiyor |
| F1.5 | `rag/embedding/`: Ollama embed istemcisi (paketleme, görev önekleri seçeneği varsayılan kapalı, CPU modu seçeneği) | `@ollama` testi geçiyor |
| F1.6 | `services/ingestion.py`: tekilleştirme, ilerleme geri çağrısı, hata olursa geri alma, `index_version` kaydı | Hata enjekte edilince yarım doküman kalmıyor |
| F1.7 | Testler: uç durum PDF'leri (bozuk, şifreli, taranmış, 112 sayfa) | Doğru hata kodları; 112 sayfa ≤ 25 sn |
| F1.8 | `docs/walkthrough/faz1.md`, ILERLEME, `v2-faz1` | – |

**Faz kabul:** Parça sayıları v1 ile aynı; Q9 sağlanıyor; testler gerçek `data/`'ya dokunmuyor; `check.ps1` yeşil.

### Faz 2: Arama ve değerlendirme altyapısı (önce ölç) (2 oturum)
**Amaç:** Üretim kodunu ölçen tek bir değerlendirme hattı kurmak, v1 sonuçlarını yeniden üretmek, sonra aramayı ölçerek iyileştirmek.

| Adım | İş | Kabul |
|---|---|---|
| F2.1 | Veri setlerini (18'lik, 63'lük, devam seti, deneme/isg/uç durum PDF'leri) `eval/datasets/`'e, v1 sonuçlarını `eval/results/v1/`'e **kopyala** (`Veri/` F9'a kadar kalır) | Dosyalar ve README |
| F2.2 | `rag/retrieval/`: Retriever arayüzü + dense arama (doküman filtresiyle) | Birim/entegrasyon testleri |
| F2.3 | `eval/runners/retrieval.py`: Recall@k + MRR, kategori kırılımı, `experiments.csv` | Komut çalışıyor |
| F2.4 | **v1 eşdeğerliği:** v1 ayarlarıyla Recall@4 = 0,95 ± 0,02, @1 ≈ 0,72, @2 ≈ 0,91. **Kapı:** tutmuyorsa sebep bulunmadan devam edilmez | Sayılar ILERLEME'de |
| F2.5 | Deneyler (her seferinde tek değişiklik): (a) embeddinggemma görev önekleri, (b) cümle/MADDE farkındalıklı parçalama, (c) BM25 + RRF, (d) MMR, (e) k ve skor eşiği, (f) isteğe bağlı pymupdf4llm. Kazananlar §11'e | Deney tablosu tam |
| F2.6 | v2 arama yapılandırması + `index_version`; `python -m app.cli reindex` | Sürüm değişince uyarı ve yeniden indeksleme çalışıyor |
| F2.7 | `rag/query/followup.py`: v1 birleştirme + genişletmeler (§5.3); devam setinde ölçüm | ≥ v1 |
| F2.8 | Testler, walkthrough, ILERLEME, `v2-faz2` | – |

**Faz kabul:** v1 eşdeğerliği kanıtlandı; seçilen yapılandırma Q1–Q2'yi ve devam setinde ≥ v1'i sağlıyor; 2. ve 43. soruların durumu raporlandı.

### Faz 3: LLM katmanı, 3 model ve istem sistemi (2–3 oturum)
**Amaç:** Sağlayıcıdan bağımsız model katmanı, BİLGE entegrasyonu, sürümlü istemler ve ölçülmüş cevap kalitesi.

| Adım | İş | Kabul |
|---|---|---|
| F3.1 | `llm/base.py` (LLMProvider: stream, iptal, kullanım ölçümü) + `OllamaProvider` (num_ctx 4096, keep_alive) | Sahte ve `@ollama` testleri |
| F3.2 | `LlamaCppProvider` (`/completion` akışı, stop, n_predict, `/health`) + `llm/process.py` (llama-server'ı F0.6 bayraklarıyla başlat, bekle, durdur; **ortam PATH'ine CUDA `bin` klasörlerini açıkça ekle** (F0.6: aksi hâlde `0xC0000135`); çökmeyi algıla; günlük `data/logs/`) | `@bilge` testi: başlat → cevap → durdur |
| F3.3 | `llm/manager.py`: kayıt defteri, uygunluk (Ollama listesi, GGUF ve exe var mı), VRAM politikası V1–V4, durumlar, boşta kapatma | 3B → BİLGE → 8B → 3B geçişi bellek hatası olmadan |
| F3.4 | İstem sistemi: şablonlar (§5.2): `rag_chat@v1` (v1 birebir), `rag_chat@v2a/b/c`, `rag_base@v1`, `general_chat@v1`; bağlam kurucu (numaralı kaynaklar, token bütçesi) | Şablon anlık görüntü (snapshot) testleri |
| F3.5 | `rag/generation/postprocess.py`: normalize "yok" tespiti, atıf ayrıştırma, cevap durumu | Birim testleri |
| F3.6 | `services/chat.py`: uçtan uca akış (§4.7) + ölçüm kaydı (retrieval_ms, ttft_ms, total_ms, token'lar, prompt_version, index_version) | Sahte sağlayıcıyla entegrasyon testi |
| F3.7 | `eval/runners/generation.py`: 63 soru × {3B v1, 3B v2a/b/c, 8B en iyi istem, BİLGE base@v1}; otomatik etiketler + elle puanlama CSV'si; isteğe bağlı 8B hakem + κ | Sonuç tablosu ILERLEME'de |
| F3.8 | Testler, walkthrough, ILERLEME, `v2-faz3` | – |

**Faz kabul:** Q3–Q6 ve Q8 sağlanıyor; sağlanmıyorsa `rag_chat@v1` varsayılan kalır ve gerekçe yazılır. BİLGE kontrolsüz üretim yapmadan duruyor ve sonuçları raporlandı (Q10).

### Faz 4: API katmanı (2 oturum)
| Adım | İş | Kabul |
|---|---|---|
| F4.1 | `main.py` uygulama fabrikası, CORS (geliştirme), AppError → JSON hata yanıtı, istek günlüğü, OpenAPI | `/docs` açılıyor |
| F4.2 | Rotalar (§4.6) ve sohbet SSE olayları | Her uç nokta için API testi |
| F4.3 | Arka plan doküman işleme kuyruğu (sıralı, tek işçi), ilerleme olayları | Çoklu yüklemede sıra ve ilerleme doğru |
| F4.4 | `app.cli migrate-v1`: `Veri/sohbetler/*.json` → SQLite; `Veri/dokumanlar/*.pdf` yeniden işlenir (dosya adları v1 Chroma etiketlerinden okunur) | v1 sohbetleri ve dokümanları v2'de görünüyor |
| F4.5 | Sorgu kaydı + `GET /api/logs/export.csv` | Excel'de doğru açılıyor |
| F4.6 | API testleri (TestClient, sahte LLM, geçici veri klasörü), `scripts/dev-backend.ps1` | `check.ps1` yeşil |
| F4.7 | Walkthrough, ILERLEME, `v2-faz4` | – |

**Faz kabul:** Tüm uç noktalar testli; `curl` ile SSE akışı görülüyor; istemci bağlantıyı kesince üretim duruyor; v1 verisi taşındı.

### Faz 5: Frontend temeli, tasarım sistemi ve uygulama kabuğu (2 oturum)
| Adım | İş | Kabul |
|---|---|---|
| F5.1 | Vite + React 19 + TS (strict) iskeleti, Tailwind v4, `@/` takma adı, ESLint, Prettier, Vitest, `/api` vekili (proxy) | `npm run build` geçiyor |
| F5.2 | shadcn başlatma + liquid-glass kurulumu (F0.7'deki sabit sürümler), `components/liquid-glass/` satıcı kodu + lisans notu, geliştirmeye özel vitrin sayfası (`/dev/glass`), WebGL bağlam sayımı | G2 bütçesi doğrulandı |
| F5.3 | Tasarım belirteçleri (§6.7), yerel font, kampüs arka planı (optimize edilmiş, `Gorseller/`'den **kopya**), `components/ui` sarmalayıcıları | Vitrinde tüm belirteçler görünüyor |
| F5.4 | AppShell + yönlendirme (§6.1), sayfa başına kaydırma kapsayıcısı | Rotalar arası geçiş çalışıyor |
| F5.5 | Topbar + `useScrollDirection` (T1–T8) + birim testleri | T1–T8 test ve elle doğrulandı |
| F5.6 | Sidebar (S1–S8); sohbet ve kütüphane listeleri TanStack Query ile API'ye bağlı | S1–S8 doğrulandı |
| F5.7 | API istemcisi: `openapi-typescript` ile tipler (`npm run gen:api`), fetch sarmalayıcısı, SSE ayrıştırıcı, hata → toast eşlemesi | Tipler üretiliyor, istemci testleri geçiyor |
| F5.8 | Walkthrough, ILERLEME, `v2-faz5` | – |

**Faz kabul:** T1–T8 ve S1–S8 sağlanıyor; `npm run lint && npm run typecheck && npm run test && npm run build` yeşil; uygulama internetsiz açılıyor (CDN yok); DevTools performans kaydında animasyonlar ≥ 55 fps.

### Faz 6: Sohbet deneyimi (2 oturum)
| Adım | İş | Kabul |
|---|---|---|
| F6.1 | Sohbet listesi: tarih grupları, arama, yeniden adlandırma, .md indirme, onaylı silme | Bileşen testleri |
| F6.2 | Mesaj görünümü: balonlar, markdown, atıf rozetleri (üzerine gelince alıntı, tıklayınca sayfa) | – |
| F6.3 | Akış: SSE, yazıyor göstergesi, Durdur (AbortController), Yeniden üret, Kopyala, akıllı otomatik kaydırma + "↓ En sona git" | Durdur ≤ 300 ms |
| F6.4 | Composer: cam giriş, Enter / Shift+Enter, PDF sürükle-bırak + ilerleme rozetleri, kapsam rozeti, model seçici (3 model + durum; BİLGE'nin yanında "Bilge ile geliştirilmiştir" + lisans bağlantısı) | – |
| F6.5 | Durumlar: boş durum, "yok" cevabı stili, hata bantları (Ollama kapalı, BİLGE yükleniyor, backend kapalı) | Her durum elle tetiklenip görüldü |
| F6.6 | "Kullanılan parçalar" paneli | – |
| F6.7 | Testler; demo senaryosunun 1–5. adımları v2'de elle doğrulanır; ILERLEME, `v2-faz6` | – |

**Faz kabul:** Demo adımları çalışıyor; her sohbet kendi kapsamını hatırlıyor; Q8 arayüzden de sağlanıyor.

### Faz 7: Dokümanlar ve Laboratuvar (2 oturum)
| Adım | İş | Kabul |
|---|---|---|
| F7.1 | Dokümanlar sayfası: liste, çoklu yükleme alanı, dosya başına ilerleme, tekrar ve uç durum mesajları, onaylı silme | Uç durum PDF'leri doğru mesajla karşılanıyor |
| F7.2 | Doküman ayrıntısı: Önizleme (tarayıcının PDF görüntüleyicisi, `#page=N`), Metin (sayfa sayfa, metinde ara), Parçalar (sayfa/karakter, vurgulama) | Atıftan doğru sayfa açılıyor |
| F7.3 | Laboratuvar: sorgu → dense / BM25 / birleşik sıralar ve skorlar, modele gidecek parçalar, istem önizlemesi, süreler; `experiments.csv` tablosu | v1 "Arama Denemesi"nin tüm işlevini kapsıyor |
| F7.4 | Testler, walkthrough, ILERLEME, `v2-faz7` | – |

**Faz kabul:** 112 sayfalık PDF'te ilerleme akıcı; atıf → sayfa doğru; Laboratuvar jüri gösterimine hazır.

### Faz 8: Kalite, performans, erişilebilirlik (1–2 oturum)
| Adım | İş | Kabul |
|---|---|---|
| F8.1 | Kapsam: `app/rag` + `app/services` ≥ %80; frontend kritik hook ve bileşen testleri | Kapsam raporu |
| F8.2 | Hata tatbikatları: Ollama kapalı, model eksik, llama-server akışın ortasında çöküyor, backend kapalı | Her birinde anlaşılır mesaj, veri kaybı yok |
| F8.3 | Performans: rota bazlı kod bölme, paket boyutu bütçesi, görsel optimizasyonu | Bütçe ve ölçüm ILERLEME'de |
| F8.4 | Erişilebilirlik (§6.8) denetimi | Kontrol listesi tam |
| F8.5 | Tam regresyon: 3 model için arama + üretim değerlendirmesi; `docs/RESULTS.md` (v1 ↔ v2) | Tüm kapılar yeşil |
| F8.6 | (İsteğe bağlı) Playwright duman testi | – |
| F8.7 | ILERLEME, `v2-faz8` | – |

### Faz 9: Geçiş, temizlik ve teslim (1 oturum)
| Adım | İş | Kabul |
|---|---|---|
| F9.1 | Üretim modu: `npm run build` → FastAPI `frontend/dist`'i `/` altında sunar (tek port) | Node kapalıyken uygulama açılıyor |
| F9.2 | `Baslat.bat` (kökte, aynı ad) → `scripts/start.ps1`: Ollama'yı kontrol et/başlat, backend'i başlat, hazır olunca tarayıcıyı aç. BİLGE'yi gerektiğinde backend açar. `scripts/backup-data.ps1` | Masaüstü kısayolu v2'yi ≤ 10 sn'de açıyor |
| F9.3 | Eski kodun emekliliği: `git rm -r Kod .streamlit requirements.txt`; `Veri/` → test verisi `eval/`'de, çalışma verisi `data/`'da; `Notlar/` → `docs/archive/v1/`; `Gorseller/` → `frontend/src/assets/brand/`; kök `.venv` silinir | Ağaç §4.3 ile aynı |
| F9.4 | Belgeler: README (v2 kurulumu), `docs/ARCHITECTURE.md`, walkthrough seti, `docs/Demo_Senaryosu.md` v2, rapor için v1 → v2 tabloları | – |
| F9.5 | Temiz kurulum testi (geçici klasöre kopyala, README'ye göre kur) + demo provası ×2. Provada Hasan, F8.4'ten devreden elle erişilebilirlik turunu ve Q12 (T1–T8, S1–S8) kontrolünü yapar (K-26) | Hatasız; elle tur listesi işaretli |
| F9.6 | `v2.0.0` etiketi, son ILERLEME | – |

### Faz 10: Çok biçimli doküman ve analiz (2–3 oturum)
**Amaç:** "Akıllı doküman analizi" adına yakışır biçimde, kullanıcının elindeki her yaygın dosyayı ayırt etmeden okumak (taranmış dahil) ve okuduğunu yalnız aktarmak değil, kaynağını göstererek yorumlamak ve bütün olarak analiz etmek. v2'nin ölçülmüş PDF davranışı değişmez (metinli PDF'in yolu ve `index_version` aynı kalır).

**Mimari ilke (K-30): her doküman bir önizleme PDF'ine çevrilir.** Atıf birimi önizleme PDF'inin sayfasıdır; böylece kaynak bağlantısı (`#page=N`), önizleme, "Sayfayı aç" ve sayfa metinleri her biçimde aynı çalışır. Biçime göre:

| Biçim | Okuma | Birim (= önizleme sayfası) | Önizleme |
|---|---|---|---|
| PDF (metinli) | PyMuPDF `get_text` (v2 ile birebir) | sayfa | dosyanın kendisi |
| PDF (taranmış / karışık / bozuk kodlamalı sayfa) | Sayfa bazında OCR: metni çok az olan ya da okunamayan karakter oranı yüksek sayfa | sayfa | dosyanın kendisi |
| Görüntü (PNG, JPG, TIFF çok sayfalı, BMP, GIF, WebP) | OCR (MuPDF'in gömülü Tesseract'ı, `tur+eng`, tessdata_fast) | sayfa | görüntüden PDF |
| DOCX | python-docx: başlık, paragraf, liste, tablo (başlıklı satır), üst/alt bilgi, dipnot değil | dizgi motorunun sayfası | HTML → PDF (PyMuPDF Story) |
| PPTX | python-pptx: başlık, metin kutuları, tablo, grup şekilleri, konuşmacı notu; içindeki resimler OCR | slayt | slayt başına bir sayfa |
| XLSX / CSV | openpyxl (formüllerin kayıtlı değeri) / csv (ayırıcı ve kodlama tespiti); satırlar başlıklarıyla ("Ay: Ocak · Tutar: 1000") | çalışma sayfası × satır grubu | tablo sayfaları |
| TXT / MD | Kodlama tespiti (UTF-8, BOM'lu UTF-8/UTF-16, Windows-1254) | dizgi motorunun sayfası | metin sayfaları |
| HTML / HTM | PyMuPDF HTML okuyucu | sayfa | HTML → PDF |
| DOC, PPT, XLS, RTF, ODT, ODP, ODS | LibreOffice (kuruluysa, başsız) → yeni biçime çevrilip yukarıdaki yol; yoksa ne yapılacağını söyleyen mesaj | – | – |

Aramaya giden metin her biçimde `list[Page]`'dir; parçalayıcı, embedding, arama ve istemler değişmez.

| Adım | İş | Kabul |
|---|---|---|
| F10.1 | Plan, karar kaydı, kurulum: OCR dil dosyaları `scripts/setup-ocr.ps1` (→ `C:\AI\tessdata`, SHA-256 sabit; Tesseract Windows'ta ASCII olmayan yolu açamıyor), bağımlılıklar (python-docx, python-pptx, openpyxl, Pillow) sabit sürümle, `.env.example` (`ADA_TESSDATA_DIR`, `ADA_LIBREOFFICE_PATH`) | `pip install -e` temiz, OCR betiği dosyaları doğruluyor |
| F10.2 | `rag/ingestion/formats/`: biçim tespiti (uzantı + içerik imzası), `convert()` → önizleme PDF'i + sayfalar + notlar; biçim başına okuyucu; HTML → PDF dizgi yardımcısı (blok → sayfa eşlemesi); OCR modülü | Her biçim için birim testi; taranmış örnekte Türkçe karakterler doğru |
| F10.3 | Depolama ve servis: orijinal dosya + önizleme PDF'i + sayfa metinleri (`<id>.pages.json`, OCR yeniden yapılmasın); `documents` tablosuna `kind`, `ocr_pages`, `notes` (şema göçü v2, eski veritabanı bozulmaz); reindex saklanan sayfa metninden; API: kabul edilen biçimler, `/original` ucu, `DocumentOut` yeni alanlar, biçime göre hata mesajları, OCR ilerlemesi ("OCR: sayfa X / Y") | API testleri; eski (v2.0) veritabanıyla açılış testi |
| F10.4 | Kalite kapısı: metinli PDF yolu değişmedi (`index_version` aynı, arama ölçümü R@4 aynı); uç durumlar (bozuk/parolalı Office, boş dosya, yanlış uzantı, CSV `;`, Windows-1254 metin, karışık PDF, dev tablo sınırı) | `eval/runners/retrieval.py` sonucu F8 ile aynı; uç testler yeşil |
| F10.5 | Yorumlu cevap modu: `rag_analysis` (son: v4, K-34) (önce kaynak numaralı "dokümana göre" cevap, sonra açıkça ayrılmış **Değerlendirme** bölümü; kaynakta yoksa yorum yapmaz). İstek alanı `mode: strict | analysis`; varsayılan `strict` (ölçülmüş `rag_chat@v1`) değişmez. BİLGE (base) analiz modunda kendi şablonunda kalır | 3B üretim ölçümü analiz şablonuyla: "yok" 6/6, atıf geçerliliği ≥ %95; sonuç `eval/results/` |
| F10.6 | Doküman analizi: `services/analysis.py` (bölüm bölüm not çıkarma → birleştirme; özet, ana konular, önemli bilgiler (tarih, sayı, yükümlülük), değerlendirme; her maddede sayfa atfı); `document_analyses` tablosu (önbellek); SSE ucu; sohbette "özetle / ne anlatıyor" niyeti kapsamdaki dokümanların analizine yönlenir | Niyet kuralı değerlendirme setlerindeki (63 + 10) hiçbir soruyu yakalamıyor (kapı etkilenmez); 112 sayfalık PDF'in analizi tamamlanıyor, süre ölçülüp yazılıyor |
| F10.7 | Arayüz: yükleme alanı ve seçici tüm biçimler; biçim rozeti ve simgesi; doküman ayrıntısında **Analiz** sekmesi (oluştur, ilerleme, yeniden oluştur, sayfa bağlantıları), OCR/not bilgisi, "Orijinali indir"; composer'da cevap modu anahtarı (Kaynağa sadık / Yorumlu); kaynaklarda biçime göre birim (slayt/sayfa); analiz cevaplarında "(s. N)" bağlantı | Vitest + tarayıcı duman turu (geçici veri, ajanın kendi sunucusu) |
| F10.8 | Kapanış: `check.ps1`, `docs/walkthrough/faz10.md`, README/ARCHITECTURE/Demo güncel, `v2-faz10`, `v2.1.0` | Faz kabulü |

**Faz kabul:** PDF, taranmış PDF, PNG/JPG, DOCX, PPTX, XLSX, CSV, TXT, MD ve HTML yüklenip soru sorulabiliyor ve kaynak bağlantısı doğru sayfayı/slaytı açıyor; doküman analizi sayfa atıflı üretiliyor; metinli PDF'te kalite kapıları (Q1–Q9) değişmedi.
**Risk:** OCR süresi (sayfa başına ~0,5–2 sn; ilerleme gösterilir), uzun dokümanın analizi dakikalar sürebilir (önbelleğe alınır, ilerleme gösterilir), Office dosyasının önizlemesi orijinal düzenin birebir kopyası değildir (içerik aynıdır; orijinal indirilebilir).

### Faz 11: Hız ve doğruluk (2–3 oturum)
**Amaç:** Doküman bırakıldığı andan cevabın geldiği ana kadar akıcı bir kullanım. Kullanıcı yükleme, analiz ve cevap süresinden şikâyetçi (K-35). Cevapların doğruluğu da ölçülerek artırılır. Kural yine "önce ölç" (K-08): her hızlandırma ölçümle başlar ve ölçümle kabul edilir. Arama, parçalama ya da istem değişikliği §5.4 kapısından geçmeden varsayılan olmaz.

**Teşhis (Faz 8–10 ölçümlerinden):**
- **Yükleme:** 112 sayfalık PDF 13,5 sn sürüyor. Okuma bunun yalnız 0,16 sn'si; Word, PowerPoint ve metin dosyalarında okuma 0,1 sn'nin altında. Sürenin neredeyse tamamı embedding (672 parça, 32'lik paketler, tek istek hattı). Taranmış sayfada ve Word/PowerPoint içindeki resimlerde OCR sayfa başına 0,25–2,5 sn sürüyor ve tek çekirdekte sırayla çalışıyor. Arayüz iş durumunu 1–3 sn aralıkla yokluyor, biten doküman listeye bu gecikmeyle düşüyor.
- **Analiz:** 112 sayfa 40 bölümde 291 sn (3B). Bölümler sırayla işleniyor; her bölüm ~7 sn ve bunun çoğu not üretimi (en çok 380 token). Bölüm bütçesi 4096 token'lık bağlama göre küçük. Analiz yalnız kullanıcı isteyince başlıyor, "özetle" sorusu da bu yüzden dakikalarca bekletiyor.
- **Cevap:** Model sıcakken ilk token 0,50 sn, bu iyi. Yavaşlık soğuk başlangıçta: açılıştan sonraki ilk soruda 3B'nin yüklenmesi ~6,6 sn, 8B ~11,6 sn. Embedding modeli Ollama'nın varsayılan 5 dk `keep_alive`'ı dolunca bellekten düşüyor ve bir sonraki soruda yeniden yükleniyor. Açılışta ısınma yok.
- **Doğruluk:** R@4 0,95 ama R@1 0,70. 3B 90/114 puan alıyor: kayıp çoğunlukla aramada değil, modelin aldığı bağlamda ve üretimde. 500 karakterlik parça, cevabın sınırına denk gelen bilgiyi kesiyor. Test seti yalnız PDF; Word, PowerPoint, Excel ve taranmış dokümanda doğruluk hiç ölçülmedi.

**Hedefler** (kapı: en az bu; hedef: ulaşılmak istenen):

| # | Ölçüt | Şu an | Kapı | Hedef |
|---|---|---|---|---|
| H1 | 112 sayfalık PDF işleme | 13,5 sn | ≤ 10 sn | ≤ 6 sn |
| H2 | ~10 sayfalık Word: bırakmadan arayüzde "Hazır"a | F11.1 ölçer | ≤ 3 sn | ≤ 2 sn |
| H3 | 4 sayfalık taranmış PDF (OCR) | ~3,4 sn | ≤ 2 sn | – |
| H4 | 112 sayfanın doküman analizi (3B) | 291 sn | ≤ 150 sn | ≤ 90 sn |
| H5 | ≤ 30 sayfalık dokümanda analiz | elle başlatılıyor | yüklemeden sonra kendiliğinden hazır | – |
| H6 | Uygulama açıldıktan 20 sn sonra sorulan ilk soru, ilk token | ~6,6 sn | ≤ 2 sn | ≤ 1 sn |
| H7 | Sıcak ilk token (3B, medyan) | 0,50 sn | ≤ 0,6 sn (gerilemez) | ≤ 0,5 sn |
| H8 | 15 dk boşta kaldıktan sonra ilk token | F11.1 ölçer | ≤ 1 sn | – |
| D1 | Üretim puanı 3B / 8B (114) | 90 / 98 | gerilemez (§5.4) | ≥ 96 / ≥ 102 |
| D2 | Recall@1 / @4 | 0,70 / 0,95 | @4 −0,01'den fazla düşmez | ≥ 0,78 / ≥ 0,96 |
| D3 | "Yok" soruları · yanlış "yok" (3B) | 6/6 · 4 | 6/6 · ≤ 4 | 6/6 · ≤ 2 |
| D4 | Çok biçimli set (Word, PowerPoint, Excel, taranmış) | yok | F11.6 temeli | temel + 10 puan |

| Adım | İş | Kabul |
|---|---|---|
| F11.1 | Plan, karar kaydı, ölçüm temeli: `eval/runners/speed.py`. Yükleme aşama aşama (okuma/OCR, parçalama, embedding, yazma), embedding paket ve eşzamanlılık taraması, sohbet ilk token'ı (soğuk, sıcak, boşta), analiz (bölüm sayısı, bölüm süresi, rapor süresi). Ortam kaydı: Ollama sürümü, GPU, `OLLAMA_NUM_PARALLEL` | H1–H8'in "şu an" sütunu ölçümle dolu; `eval/results/F11_hiz.md` darboğazı sayıyla gösteriyor |
| F11.2 | Isınma ve bellekte tutma: açılışta arka planda embedding modeli ve varsayılan sohbet modeli ısıtılır (VRAM politikasına uyar, BİLGE'ye dokunmaz). Embedding modeline uygulama açık kaldıkça `keep_alive`. `/models` "ısınıyor" durumunu bildirir | H6, H8; H7 gerilemedi |
| F11.3 | Yükleme hattı: embedding paket boyu ve eşzamanlılık F11.1 taramasıyla seçilir; aynı metinli parçalar bir kez gömülür; OCR birden çok çekirdekte (süreç havuzu); küçük resimler (logo, simge) OCR'a girmez; arayüz iş durumunu yoklama yerine SSE akışından alır, biten doküman anında listede görünür | H1, H2, H3; `index_version` aynı; R@k aynı (vektörler değişmedi) |
| F11.4 | Analiz hızı: daha az ve daha büyük bölüm (bağlam bütçesi ölçülerek), kısa not şablonu `doc_notes@v2`, Ollama paralel üretim destekliyorsa bölümler eşzamanlı (VRAM ölçülür; Ollama ortam değişkeni değişecekse kullanıcı onayı alınır), bölüm notları akışla arayüze | H4. Analiz kalitesi v1'den geri değil: sayfa atıflarının ≥ %95'i geçerli, bütün bölümler raporda temsil ediliyor, 8B hakem karşılaştırmasında v1'den kötü değil |
| F11.5 | Önden analiz: yükleme bitince ≤ 30 sayfalık dokümanın analizi arka plan kuyruğunda kendiliğinden başlar. Sohbet isteği gelince analiz durur ve sonra saklanan bölüm notlarından kaldığı yerden devam eder. BİLGE etkinse çalışmaz. Ayar `ADA_ANALYSIS_PREFETCH`; `DocumentOut.analysis_state` (yok / sırada / sürüyor / hazır) | H5; arka plan analizi sürerken sohbetin ilk token'ı ≤ H7 + 0,3 sn |
| F11.6 | Doğruluk ölçüm setinin genişletilmesi: Word, PowerPoint, Excel ve taranmış PDF için ~30 soru ve 4 "yok" sorusu (§10 B9'un ön hazırlığı). 3B ve 8B ile temel ölçüm | Set ve temel sonuç `eval/results/F11_dogruluk.md` |
| F11.7 | Doğruluk deneyleri, tek değişkenli ve kapılı: (a) komşu parça genişletme (arama değişmez, bulunan parçanın aynı sayfadaki öncesi ve sonrası modele gider); (b) yapı parçalayıcı 700/70 (B10) üretim puanı; (c) embedding adayları `bge-m3`, `qwen3-embedding:0.6b` (Ollama üzerinden; arama ve yükleme süresi birlikte ölçülür); (d) yeniden sıralayıcı (B3), yalnız (a)–(c) yetmezse ve ek süre ≤ 300 ms ise | Kapıyı geçen varsayılan olur ve §11'e yazılır, geçmeyen raporlanır; H1 ve H7 bozulmaz |
| F11.8 | Kapanış: `check.ps1`, `docs/walkthrough/faz11.md`, RESULTS/README/Demo güncel, `v2-faz11`, `v2.2.0` | Faz kabulü |

**Faz kabul:** H1–H8 kapıları geçti. D1–D3 gerilemedi. Varsayılanı değişen her şey §11'de ölçümüyle yazılı.
**Risk:** Daha iyi embedding modeli daha yavaş olabilir (D2 ile H1 çatışır: ikisi birlikte raporlanır, karar ölçümle verilir). Ollama paralel üretimi VRAM'i zorlar (6 GB). Ollama kendini güncellerse sayılar oynar (R14: her ölçümde sürüm kaydı).

### Faz 12: Arayüz ve jüri vitrini (2 oturum)
**Amaç:** Ürünün en güçlü yanı olan "kaynak gösterme" ekranda saklanmasın, öne çıksın. Jüri iç işleyişi ve ölçümleri tek tıkla görsün. Faz 11'in verdiği yeni bilgiler (analiz durumu, süreler, anlık iş durumu) arayüzde kullanılır.

| Adım | İş | Kabul |
|---|---|---|
| F12.1 | Kaynak paneli: atıfa tıklanınca uygulamadan çıkılmaz. Sağdan kayan bölünmüş görünümde PDF doğru sayfada açılır, kullanılan parça üstte alıntı kutusunda durur, `[1] [2] [3]` arasında geçilir, `Esc` kapatır. Parçanın sayfa üstünde vurgulanması pdf.js gerektirir; bağımlılık kararı ve gerekçesi §11'e yazılır | Vitest; atıf → panel → doğru sayfa; yeni sekme açılmıyor |
| F12.2 | Kaynak kartları cevabın altında varsayılan olarak görünür (biçim simgesi, dosya, sayfa, iki satır alıntı, skor çubuğu). Kanıt şeridi: model · kaynak sayısı · ilk token · toplam süre (`metrics`). Metindeki `[n]` ile n. kart karşılıklı parlar | Vitest; hareket azaltmada parlama yok |
| F12.3 | Kapsam tek yerde: yazı kutusunun üstünde kaldırılabilir doküman çipleri. Kenar kütüphanesi seçim değil gezinme listesi olur, satır menüsünde "Bu dokümanla sohbet et". Kapsam boşken ne olduğu açık yazılır | Kapsam seçimi yalnız bir yerde; mevcut testler uyarlanmış |
| F12.4 | Boş sohbet: doküman yoksa büyük bırakma alanı; varsa şablon öneri kartları ("Bu dokümanı özetle", "Önemli tarihler ve yükümlülükler"…). Pencerenin her yerine dosya bırakılabilir. Akış durumu adım adım: Aranıyor → N parça bulundu → Yazıyor | Vitest; öneriler istem değişikliği içermez (kapı gerekmez) |
| F12.5 | Dokümanlar: kart ızgarası, ilk sayfa küçük resmi (backend'de tek uç), "Analiz hazır" rozeti (F11.5), birincil eylem "Sohbete başla". Ayrıntı sayfası bölünmüş: solda önizleme, sağda Analiz / Metin / Parçalar. Analiz bölüm kartları hâlinde; "Raporu indir" | Vitest + tarayıcı duman turu |
| F12.6 | Laboratuvar: alt sekmeler (Arama denemesi · İstem · Ölçümler). Yöntemler yan yana sütunlarda, skor çubuklu, aynı parça aynı renkte. Ölçümler panosu: kalite kapıları (Q1–Q12, H1–H8) kartları ve deneylerin Recall@k grafiği | Vitest; ilk JS bütçesi (300 KB gzip) korunur |
| F12.7 | Cila: segmentli cevap modu kontrolü, tek `Banner` bileşeni, kullanıcı mesajı sağda balon ve asistan cevabı geniş okuma yüzeyinde, `Ctrl+K` komut paleti, Laboratuvar'da tutarlı cam `Select` | Vitest, eslint, erişilebilirlik denetimi |
| F12.8 | Kapanış: `check.ps1`, `docs/walkthrough/faz12.md`, Demo senaryosu, `v2-faz12`, `v2.3.0` | Faz kabulü |

**Faz kabul:** Kaynak uygulama içinde açılıyor. Kapsam tek yerden yönetiliyor. Laboratuvar ölçümleri gösteriyor. §6.3, §6.4 ve §6.8 ölçütleri bozulmadı.

### Faz 13: ÇÜ mevzuat testi (teslim 28 Aralık 2026)
**Amaç:** Danışman hocanın verdiği 116 senaryoluk test (`CU_RAG_Test_Senaryolari.xlsx`) uygulamaya sorulur, sonuçlar aynı tabloya işlenir ve uygulamanın gerçek üniversite mevzuatındaki zayıf yanları ölçülerek düzeltilir. Yalnız `ministral-3:8b` denenir (K-41). Tez yazısı bu fazın dışındadır; ama önce/sonra sayıları tezde kullanılacak biçimde saklanır.

**Test seti:** 34 personel, 58 öğrenci, 10 ileri düzey, 4 çok turlu, 10 kandırmaca (adversarial). Kaynaklar: Genel Sekreterlik'in personel ve öğrenci mevzuatı sayfaları.

| Adım | İş | Kabul |
|---|---|---|
| F13.1 | Mevzuatı indir: `eval/runners/mevzuat.py download` iki dizin sayfasındaki PDF'leri `eval/datasets/mevzuat/` altına okunur adlarla alır. PDF'ler git dışı; `manifest.csv` (başlık, adres, SHA-256, tarih) depoda | Dizindeki her belge indi ya da nedeniyle listelendi |
| F13.2 | Okunabilirlik: `mevzuat.py check` her belgeyi uygulamanın kendi okuma hattından geçirir (sayfa, OCR'lı sayfa, karakter, madde sayısı) | Her belge için sonuç; sorunlu belgeler adıyla listelendi |
| F13.3 | Soru betiği: Excel'den 116 senaryoyu okur, geçici kütüphanede 8B'ye sorar (çok turlular aynı sohbette sırayla), cevap, kaynak, süre ve token'ı Excel'in **kopyasına** yazar. Hocanın dosyası değiştirilmez | Küçük bir örnekle uçtan uca çalışıyor; yarıda kalınca kaldığı yerden sürüyor |
| F13.4 | Referans cevaplar: her soru için taslak cevap, kaynak doküman ve madde; alıntı belgede birebir doğrulanır. Taslak, ölçülen modelden alınmaz. Kullanıcı onaylar | 116 satır dolu; onaysız taslaklar işaretli |
| F13.5 | Temel ölçüm: bugünkü varsayılanlarla 116 soru; puanlama (0–100 ve Başarılı / Kısmen / Başarısız), hata türlerine göre döküm | Puan tablosu `eval/results/`'ta |
| F13.6 | İyileştirme: en çok puan kaybettiren nedenlere tek değişkenli deneyler. Varsayılan olacak değişiklik §5.4 kapısından geçer. 25 Aralık'ta durur | Her deney kayıtlı; kapıyı geçmeyen varsayılan olmadı |
| F13.7 | Son koşu ve kapanış: doldurulmuş Excel, kısa sonuç özeti, `docs/walkthrough/faz13.md`, `v2-faz13` | Faz kabulü |

**Faz kabul:** 116 senaryonun hepsinin cevabı, kaynağı, puanı ve sonucu tabloda. Referans cevaplar kullanıcı onaylı. Önce/sonra puanları aynı koşullarda ölçülmüş.

---

### Faz 14: 8B'nin potansiyeli: hız, arama ve cevap düzeni
**Amaç:** Kullanıcı 17 Aralık'ta sonuçları yeterli bulmadı: cevaplar yavaş (ortanca 27,7 sn), bazen yanlış, bazen gereksiz "yok/hayır" ve fazla uzun. Faz 14 bütün hattı (model çalıştırma, parçalama, arama, istem, çok turlu sohbet, arayüz) baştan inceler ve bulunan nedenleri tek tek giderir. Faz 13'ün son koşusu (F13.7) bu fazın sonucuyla yapılır; saklı 34 soru o ana kadar okunmaz.

| Adım | İş | Kabul |
|---|---|---|
| F14.1 | 8B'yi bütünüyle GPU'da çalıştır: IQ4_XS GGUF + mevcut llama-server derlemesi; BİLGE ile aynı süreç yönetimi. Embedding CPU'ya | Üretim ≥ 30 token/sn; GGUF yoksa Ollama'ya düşer; uygulama kapanınca süreç kalmaz |
| F14.2 | Arama: dense 40 + BM25 40 → RRF 50 aday → `bge-reranker-v2-m3` → birim ve belge düzeltmesi. Kısaltma sözlüğü | Referans alıntısı isabeti artar; 63'lük sette R@4 düşmez; sıralayıcı yoksa arama çalışır |
| F14.3 | İstem `rag_chat@v4`: üç örnek + dilbilgisi (GBNF) ile HÜKÜM → DEĞERLENDİRME → CEVAP. Kullanıcıya yalnız CEVAP akar | Cevap kısa ve soruyu doğrudan cevaplar; biçim her cevapta tutar |
| F14.4 | Çok turlu sohbet: önceki sözler hem aramaya hem isteme girer; talimat sızdırma isteği modele gitmez | Devam seti gerilemez; çok turlu senaryolar iyileşir |
| F14.5 | Ölçüm: 82 geliştirme sorusu uygulamanın kendisiyle; 63'lük set, çok biçimli set, devam soruları; üç model | §5.4 kapısı; geçmeyen model kendi eski ayarında kalır |
| F14.6 | Arayüz: katlanır "Dayanak", atıf yapılan kaynaklar önde, aşama mesajları | Arayüz testleri yeşil |
| F14.7 | Kurulum betiği (`setup-models.ps1`), belgeler, duman testi, `docs/walkthrough/faz14.md`, `v2-faz14` | `check.ps1` yeşil; temiz kapanış |
| F14.8 | Kullanım geri bildirimi: soruyu saran tırnaklar atılır; yapay zekâ uyarısının zemini | Tırnaklı ve tırnaksız soru aynı cevabı alır |

**Faz kabul:** 82 geliştirme sorusunda puan F13.6'nın (67,0) üstünde, cevap süresi ortancası 15 sn'nin altında; saklı 34 soru bir kez, en sonda puanlandı.

---

### Faz 15: Sohbet arayüzünün son hâli
**Amaç:** Hasan'ın 21 Aralık'taki on maddelik arayüz geri bildirimi. Bilgi ve işlev eksilmeden sohbet ekranı sadeleşir: ana cevap önde, kanıt tek tık uzakta. Backend, arama, istem ve model ayarları değişmez (değerlendirme kapısı gerekmez).

| Adım | İş | Kabul |
|---|---|---|
| F15.1 | Kaydırma mimarisi: mesajlar kendi kaydırma kutusunda, yazı kutusu onun altında kardeş satır (`sticky` değil). Boş sohbet ekrana oturur; yapay zekâ uyarısı ve imza yazı kutusunun altında tek satır | Boş sohbette taşma 0 px; mesaj yazı kutusunun arkasına ya da altına geçmiyor; son mesaj tam okunuyor; T1–T8 bozulmadı |
| F15.2 | Cevap modu kontrolü satıcının cam merceğiyle (`GlassLens`), `components/ui/Segmented`; öneri kartları ve "Sorunu yaz" yazısı kalkar | Klavye ve kapalı durum aynı; WebGL bağlamı ≤ 4 (G2); WebGL'siz ve hareket azaltmada okunur |
| F15.3 | Kenar menüsü: "Dosya ekle" Kütüphane başlığının yanında sabit; sohbetler ve dokümanlar ayrı ayrı kayar | 53 dokümanda düğme hep görünür; S1–S8 bozulmadı |
| F15.4 | Kanıt alanı: varsayılan kapalı, tek satır kapsüller (Değerlendirme · Kaynaklar · dosya ve sayfa) + ince alt satır (model, süre, eylemler). Değerlendirme ve kaynaklar ayrı renkli kartlarda açılır; model adında "daha doğru" yok | Kapalı alan eskisinden en az %60 kısa; bütün eski bilgiler açılınca erişilebilir |
| F15.5 | Gerçek tarayıcıda önce/sonra karşılaştırması, `check.ps1`, belgeler, `docs/walkthrough/faz15.md`, `v2-faz15` | Faz kabulü |
| F15.6 | PÖL logosu: kenar menüsü (üstte logo, altta amblem ve imza, daraltılmışta simge), boş sohbet, cevap başlığı, sekme simgesi | Logo dosyaları değişmeden sunulur; açık/kapalı menü, boş/dolu sohbet ve dar pencere tarayıcıda denetlendi; `check.ps1` kontrolleri yeşil |
| F15.7 | Kenar menüsü: Model ve Yaratıcılık açılıp kapanan "Ayarlar"da (kapalı başlar, seçili model görünür); logo 130 px; açılan yer listelere. Yer daralınca önce Sohbetler kısalır, hiç sohbet yoksa yazısı kadar yer tutar | 1920×940 ve 1536×730 pencerede, ayarlar kapalıyken Kütüphane'de en az 4 doküman |
| F15.8 | Düğme adları: "Yükle" (Kütüphane), "Sohbete yükle" ve "Kütüphaneden seç" (yazı kutusu); davranış aynı | Eski adlar arayüzde kalmaz; dar pencerede yazı kutusu taşmaz |
| F15.9 | Kenar menüsünde ağırlık Sohbetler'de (K-51): Sohbetler alanın %60'ına kadar büyür, Kütüphane'nin korunan yeri dört dokümandan ikiye iner; sohbet azsa boş yer Kütüphane'ye geçer | 1536×730'da 12 sohbetle Sohbetler eskisinden yüksek, Kütüphane'de en az 2 doküman tam görünür, Yükle düğmesi görünür; `check.ps1` yeşil |

**Faz kabul:** On maddenin hepsi tarayıcıda ölçülerek doğrulandı ya da doğrulanamayan açıkça yazıldı.

### Faz 16: Büyük tablolar (Excel ve CSV)
**Amaç:** `Güneş Paneli Kalite Verisi Genişletilmiş.xlsx` (41.570 satır, 20 sütun) yüklenebilsin ve "kaç tane", "ortalama kaç", "en çok hangisi" soruları bütün satırlar üzerinden doğru cevaplansın. Parça araması tek soruda en çok ~27 satır gösterebildiği için sayım yapamaz; hesabı veritabanı yapar (K-52).

| Adım | İş | Kabul |
|---|---|---|
| F16.1 | Vektörler Chroma'ya paket paket yazılır; satır sınırı 20.000 → 50.000 | 5461'den çok parça yazılır ve okunur (test); gerçek dosyanın bütün satırları okunur |
| F16.2 | Tablo deposu: satırlar yüklemede dokümana ait SQLite dosyasına da yazılır. Büyük tabloda satırlar vektöre çevrilmez; sütun özeti ve ilk 1000 satırın önizlemesi üretilir | Gerçek dosya 2 dakikadan kısa sürede yüklenir; satır sayısı ve toplamlar openpyxl ile aynı; küçük tablo ve PDF yolu değişmez |
| F16.3 | Tablo sorusu: model yalnız işlem, sütun ve filtre seçer (JSON şemasıyla sınırlı), sorguyu kod kurar ve çalıştırır. Cevapta kullanılan filtre görünür; tabloya uymayan soru olağan aramaya gider | Beklenen sonucu elle yazılmış sorularda ölçülür, sonuç yazılır; tablo olmayan kapsamda davranış aynı |
| F16.4 | Gerçek dosyayla uçtan uca deneme, `check.ps1`, `docs/walkthrough/faz16.md`, `v2-faz16` | Faz kabulü |

**Faz kabul:** Gerçek dosya yüklenir, tablo soruları ölçülmüş doğrulukla cevaplanır, mevzuat sorularının yolu değişmez.

### Faz 17: Karadelik teması
**Amaç:** Hasan'ın 24 Aralık isteği: yeni arka plan fotoğrafı, yeni logo ve yeni Başlat simgesi; bütün renkler bu görsellere uyar. Yerleşim, işlev, cam tasarımı ve bulanıklık değişmez (K-53).

| Adım | İş | Kabul |
|---|---|---|
| F17.1 | Arka plan, logo, sekme ve kısayol simgesi; renk belirteçleri ve bileşen renkleri yeşilden bakıra; grafik renkleri | Süs amaçlı yeşil kalmaz; ekrandaki yazılarda ölçülen kontrast ≥ 4,5:1; bulanıklık 4 px; `check.ps1` kontrolleri yeşil |

**Faz kabul:** Üç sayfa, sohbet, komut paleti ve dar pencere tarayıcıda denetlendi.

---

### Faz 18: Senaryo testinin son koşusu ve teslim
**Amaç:** Hocanın 116 senaryosu uygulamanın bugünkü hâline baştan sorulur, puanlanır ve hocanın tablosu bütün sütunlarıyla doldurulup teslim edilir. 17 Aralık koşusundan (`mevzuat_f14b`) sonra F14.8, Faz 16 ve K-48 geldi; o koşunun tablosunda puan, sonuç ve referans sütunları da boştu. Yalnız 8B, varsayılan ayarlar (K-41, K-56).

| Adım | İş | Kabul |
|---|---|---|
| F18.1 | Kod dondurulur; tam koşu: `senaryo run --label mevzuat_f18` | 116 senaryo / 128 mesaj, 0 hata; koşunun sürümü kayıtlı |
| F18.2 | Puanlama: her cevap referansla karşılaştırılır (ölçüt: `eval/README.md`), `mevzuat_f14b` ile kıyaslanır | P29 dışında 115 soru puanlı; düşen ve yükselen sorular listeli |
| F18.3 | `puan excel` cevapların yanına referans, kaynak doküman, madde, zorunlu bilgiler, yasak iddialar, cevaplanabilirlik, ek bilgi, sürüm, sonuç, puan ve not sütunlarını da yazar | Hocanın dosyası değişmez (test); boş kalan hücrelerin nedeni belli |
| F18.4 | Hasan'ın kontrolü: 20–30 sorunun bağımsız puanı, düşük puanlı soruların referansları, P29'un hocaya sorulması | İki puan arasındaki fark yazılı |
| F18.5 | Kapanış: sonuç özeti, son Excel, `docs/walkthrough/faz18.md`, `v2-faz18` | `check.ps1` yeşil; Excel teslime hazır |

**Faz kabul:** 116 senaryonun cevabı, kaynağı, referansı, puanı ve sonucu tabloda; puanı kimin verdiği ve bilinen hatalar özette açık.

### Faz 19: Tez hazırlığı
**Amaç:** Projenin son hâli, tezde anlatılacak düzende tek dosyada toplanır. Kod, arama, istem ve model ayarı değişmez (K-58).

| Adım | İş | Kabul |
|---|---|---|
| F19.1 | `docs/tez/TEZ_FAZLARI.md`: 7 konu aşaması, yazım kuralları, karşılaştırılan seçenekler, kullanılacak sayılar, sınırlılıklar, açık işler | Sayılar kaynak dosyalarla karşılaştırıldı; geri alınan kararlar aşama anlatımında yok |
| F19.1b | Laboratuvar → Ölçümler ekranı: v1 yazıları kalkar, eskimiş üç sayı güncellenir (K-59) | Yalnız ekrandaki metin değişir; `check.ps1` kontrolleri yeşil |
| F19.1c | Tez skill'lerinin araştırılması, kurulması ve denenmesi: `docs/tez/SKILL_KURULUMU.md` (K-62) | Dokuz skill yeni oturumda görünüyor; denenen ve denenmeyen işlevler ayrı yazıldı; uygulama bağımlılıkları değişmedi |
| F19.2 | Tezin yazılması | Kullanıcının ayrı komutuyla başlar; `TEZ_FAZLARI.md` §7 önce gözden geçirilir |

---

## 9. Risk kaydı

| # | Risk | Olasılık | Etki | Önlem |
|---|---|---|---|---|
| R1 | liquid-glass beta (v3.4), UI SDK'nin API'si değişebilir | Orta | Orta | Sürüm sabitleme, satıcı kodu repoda, `components/ui` sarmalayıcı katmanı; yedek olarak aynı sarmalayıcının CSS `backdrop-filter` sürümü |
| R2 | WebGL2 bağlam sınırı (Slider/Switch/Checkbox ayrı bağlam açar) | Yüksek | Orta | G2 kuralı, F5.2'de bağlam sayımı |
| R3 | 6 GB VRAM: BİLGE (5,0 GB) + KV önbelleği + embedding sığmayabilir | Yüksek | Yüksek | F0.6 spike, KV q8, kısmi GPU katmanı, embedding CPU'da, tek model politikası |
| R4 | BİLGE Base model: sohbet şablonu yok, durmayabilir ya da konudan sapabilir | Yüksek | Orta | Completion + few-shot + stop + n_predict; "deneysel" etiketi; dürüst raporlama |
| R5 | BİLGE lisansı (`bilge-community-1.0`) | ~~Düşük~~ Kapandı | Orta | F0.6'da okundu: akademik ve yerel kullanım serbest; TÜBİTAK onayı ima edilmez; raporda BibTeX atfı; arayüzde "Bilge ile geliştirilmiştir" notu (bkz. `docs/spikes/bilge.md`) |
| R6 | Repo dışı bağımlılık (`C:\AI\llama-bilge` özel derlemesi) | Orta | Orta | Yollar `.env`'de, sağlık kontrolü; BİLGE yoksa arayüz "kurulu değil" der, diğer 2 model çalışır |
| R7 | Yeniden yazım teslim tarihinden uzun sürebilir | Orta | Yüksek | `v1-streamlit` her an gösterilebilir; değer önce backend ve ölçümde birikir; teslim tarihi öğrenilince fazlara tarih yazılır |
| R8 | Hasan kodu savunamaz | Orta | Yüksek | Her faz sonunda Türkçe walkthrough, Türkçe docstring, sade kalıplar; F9'da anlatım provası |
| R9 | Ajan değişiminde (bir kod ajanından diğerine) bağlam kaybı | Yüksek | Orta | AGENTS.md + ILERLEME protokolü, adım başına commit, 🔄 işareti, `[yarım]` commit'leri |
| R10 | İstem değişikliği 3B'yi kötüleştirir (v1'de "önce bul" böyle olmuştu) | Orta | Orta | Tek değişkenli deneyler + kalite kapısı |
| R11 | Windows'a özgü sorunlar: CRLF, PowerShell, kullanıcı klasöründeki "Ö" (npm/pip önbellek yolları) | Orta | Düşük | `.gitattributes`; gerekirse `npm config set cache C:\npm-cache` |
| R12 | İnternetsiz çalışma ilkesinin ihlali (CDN font, telemetri) | Orta | Orta | Yerel font, Chroma telemetrisi kapalı, F8'de ağ bağlantısı kesik test |
| R13 | Veri kaybı (v1'de kütüphane iki kez boş bulundu) | Orta | Yüksek | Mutlak yollar, testlerde geçici veri klasörü, `backup-data.ps1` |
| R14 | Ollama Windows'ta kendini otomatik günceller; embedding sayıları oynar (F8'de 0.40.21 → 0.40.22, R@1 0,72 → 0,70) | Yüksek | Orta | Her ölçümde `ollama --version` kaydı; demo öncesi otomatik güncelleme kapatılır; v1 ile karşılaştırma aynı ortamda yapılır (K-24) |

---

## 10. Backlog (kapsam dışı, aday işler)

| # | İş | Not |
|---|---|---|
| B1 | ~~OCR (taranmış PDF)~~ | Faz 10'a alındı (K-29) |
| B2 | ~~DOCX/XLSX desteği~~ | Faz 10'a alındı (K-29) |
| B3 | Yeniden sıralayıcı (bge-reranker-v2-m3) | VRAM ve süre maliyeti ölçülmeli; F11.7 (d) adayı |
| B4 | bge-m3 embedding | Türkçede güçlü, ~1,2 GB; F11.7 (c) adayı |
| B5 | 8B ile soruyu yeniden yazma | v1'de 8/10 ama yavaştı |
| B6 | BİLGE instruction tuning (LoRA) | 6 GB'ta pratik değil, gelecek çalışma |
| B7 | Masaüstü sarmalayıcı (Tauri/pywebview) | Tarayıcısız görünüm |
| B8 | Çok kullanıcı / giriş | – |
| B9 | **Hocanın dokümanları gelince:** yeni test seti + değerlendirme | Tetiklemeli iş; herhangi bir fazdan sonra araya alınabilir |
| B10 | Yapı farkındalıklı parçalama (`structure`, 700/70): F2.5'te R@1 0,79, MRR 0,849 ama R@2 0,84 (taban 0,91). Üretim puanına etkisi Faz 3 ölçüm altyapısıyla ölçülebilir | `eval/results/F2_deneyler.md`; F11.7 (b) adayı |
| B11 | pymupdf4llm (başlık/tablo korumalı okuma) | Test dokümanlarında tablo yok; B9 ile birlikte değerlendirilir |
| B12 | `rag_chat@v2d` (kurallar kullanıcı mesajında + numaralı kaynak + atıf): 3B 98–99/114, yanlış "yok" 1–2, atıf 55/55; ama gerçek "yok" 4–5/6 (Q6 6/6 değil). "Yok" kuralı güçlendirilip yeniden ölçülecek | F3.7, `eval/results/F3_uretim.md` |

---

## 11. Karar kaydı

| # | Tarih | Karar | Gerekçe | Kaynak |
|---|---|---|---|---|
| K-01 | 2026-12-12 | Arayüz React 19 + Vite + TS + Tailwind v4 + liquid-glass | Kullanıcı isteği; kütüphane React 19 ve Tailwind v4 istiyor | Kullanıcı |
| K-02 | 2026-12-12 | Backend FastAPI (Python kalır) | RAG ekosistemi ve v1'in ölçülmüş kodu Python'da; SSE ve OpenAPI → TS tipleri | Teknik lider |
| K-03 | 2026-12-12 | LangChain kaldırılır (sadece `langchain-text-splitters` kalır) | Daha az soyutlama, daha kolay anlatım. Doğrudan bağımlılık 11 (dev hariç). Toplam paket sayısı chromadb'nin alt bağımlılıkları yüzünden 119 (F0.5'te ölçüldü); kazanç sayıda değil netlikte: ne neden kurulu, `pyproject.toml`'da yazılı | Teknik lider |
| K-04 | 2026-12-12 | SQLite (SQLAlchemy 2) + Chroma yalnızca vektörler için | JSON/CSV kırılganlığı (A7) | Teknik lider |
| K-05 | 2026-12-12 | Üretimde tek süreç: FastAPI derlenmiş frontend'i sunar | Demo bilgisayarında Node gerekmez | Teknik lider |
| K-06 | 2026-12-12 | BİLGE özel `llama-server` ile, completion API ve few-shot istemle | Tokenizer `bilge` özel derleme istiyor; `chat_template` yok (Base) | Teknik lider (GGUF analizi) |
| K-07 | 2026-12-12 | Kod adları İngilizce; yorum, docstring, arayüz ve belgeler Türkçe | Sektör standardı + Hasan'ın anlatabilmesi | Teknik lider (itiraz edilebilir) |
| K-08 | 2026-12-12 | Önce ölç (eval-first): her RAG/istem değişikliği kalite kapısından geçer; değerlendirme üretim kodunu kullanır | A5, B8 | Teknik lider |
| K-09 | 2026-12-12 | `main` üzerinde adım başına commit, faz başına etiket; uzun ömürlü dal yok | Tek geliştirici + ajan devri basit kalsın | Teknik lider |
| K-10 | 2026-12-12 | Legacy Streamlit F9'a kadar çalışır kalır | Ara gösterimde yedek | Teknik lider |
| K-11 | 2026-12-12 | v2 için ayrı sanal ortam: `backend\.venv`; kök `.venv` F9'da silinir | Temiz bağımlılık, legacy bozulmaz | Teknik lider |
| K-12 | 2026-12-12 | Paket yöneticisi npm | Node ile geliyor, ek araç yok | Teknik lider |
| K-13 | 2026-12-12 | Bilgi mimarisi: Sohbet · Dokümanlar · Laboratuvar | C7 | PO |
| K-14 | 2026-12-12 | v1 ürün kararları korunur: doküman seçili değilse genel sohbet; varsayılan model 3B | Hasan'ın 10 Aralık kararları | Hasan |
| K-15 | 2026-12-12 | Devam sorusunda kural tabanlı birleştirme varsayılan kalır | v1 ölçümü (8/10, sıfır ek süre) | v1-Faz 4 |
| K-16 | 2026-12-12 | 3 model: ministral-3:3b, ministral-3:8b, BİLGE 9B Base | Kullanıcı isteği | Kullanıcı |
| K-17 | 2026-12-12 | Yürütme komutu "Faz N'e başla"; bu komut o fazın plandaki kurulum adımlarını da onaylar | Kullanıcı isteği: tek görev faz başlatmak | Kullanıcı |
| K-18 | 2026-12-12 | v2 arama: hibrit (dense + BM25, 5 harf kök, RRF k=60, aday 10); parçalama v1 500/50, öneksiz, temizlik yok, k=4, skor eşiği yok | F2.5: R@4 0,95→0,96, R@8 0,98→1,00, MRR 0,830→0,835, R@1/R@2 eşit; aday 8–20 aralığında kararlı. Önekler, MMR, temizlik, yapı parçalama kapıyı geçmedi (`eval/results/F2_deneyler.md`) | Ölçüm |
| K-20 | 2026-12-12 | Varsayılan arama dense'e döner (K-18 geri alındı); varsayılan istem `rag_chat@v1` kalır; 8B hakem `h2` | F3.7 üretim kapısı (3B, v1 istemi): dense 90/114, yok 6/6, yanlış yok 4 ✔; hibrit 86/114, 5/6, 6 ✘. v2a/b/c 103–106 ama gerçek "yok" 2/6 (uydurma) ✘. Hakem h2: 456 elle puanlı v1 cevabında κ 0,73, ağırlıklı κ 0,90, kapı tabanları birebir (91/91, 97/97) | Ölçüm |
| K-19 | 2026-12-12 | Devam sorusu kuralı v1 kalır; "kısa soru" kuralı reddedildi, ek bağlantı kelimeleri (v2a) aday olarak kodda | F2.7: v1 + hibrit arama 10/10, kontrol ihlali 0/2; kısa soru kuralı konu değişimini birleştirdi (1/2 ihlal); v2a fark yaratmadı | Ölçüm |
| K-21 | 2026-12-12 | React DOM ve tip paketleri tarayıcı çizimi ve strict denetim, @vitejs/plugin-react ve @tailwindcss/vite derleme, typescript-eslint TS lint için kullanılır. | §4.2 araçlarının bağdaştırıcıları | F5.1 |
| K-22 | 2026-12-12 | openapi-typescript 7.13.0 geliştirme bağımlılığıdır. | F5.7 kapsamında HTTP ve SSE tiplerini FastAPI şemasından yeniden üretir. | PLAN §8 F5.7 |
| K-23 | 2026-12-12 | jsdom ve Testing Library kullanıcı etkileşimli React bileşen testleri için geliştirme bağımlılığıdır. | F6.1 kabul ölçütü | Faz 6 |
| K-24 | 2026-12-12 | Kalite kapılarındaki v1 karşılaştırması aynı ortamda yapılır. Q2: v1 ve v2 Ollama 0.40.22'de 0,70 = 0,70 → geçti. Arama ve varsayılanlar değişmedi | Ollama 07:18'de 0.40.21 → 0.40.22 güncellendi. v1'in kendi kodu bugün R@1 0,70 veriyor; 57/57 kanıt sırası v2 ile aynı (`eval/results/f8_v1_ayni_ortam.md`). Kapının amacı "v1'in gerisine düşmemek" | Ölçüm (F8.5) |
| K-25 | 2026-12-12 | Q6 ("yok" 6/6) sohbet modelleri 3B ve 8B içindir. BİLGE Q10 ile değerlendirilir; "yok" 5/6 (soru 39) sınırlılık olarak raporlanır | v1'de BİLGE yoktu. Base model F3'te de aynı soruda 5/6 aldı ve Faz 3 bu şekilde kapandı. Arayüzde "deneysel" etiketi var (R4) | F3 emsali, F8.5 |
| K-26 | 2026-12-12 | F8.4 ve Q12'nin elle kabul turu (fiziksel klavye, ekran okuyucu, cam üstü kontrast, %200 yakınlaştırma, mobil) F9.5 demo provasına taşınır. Faz 8 otomatik denetimle kapanır | Bu tur yalnız Hasan'ın cihazında yapılabilir; kullanıcı Faz 9'a geçilmesini istedi. Otomatik denetim tam (`docs/accessibility-faz8.md`) | Kullanıcı |
| K-27 | 2026-12-12 | F9.5 provası sonrası arayüz cilası: composer altta, ikinci model seçici kaldırıldı (sidebar'daki tek kaynak), başlık/etiket baloncukları, butonlar, alanlar ve kartlar için uygulamaya ait CSS cam katmanı (`styles/glass.css`: backdrop-filter, parlama, yaylı hover/basma). WebGL cam yalnız büyük krom yüzeylerde kalır (G1/G2). Odak çerçevesi yerine görünür yumuşak yeşil parıltı | Kullanıcı isteği. Çok sayıda WebGL cam öğesi performansı düşürür (spike notu 7); CSS cam aynı görünümü bağlam açmadan verir ve WebGL yokken de çalışır (G4) | Kullanıcı |
| K-28 | 2026-12-13 | GitHub'a private yükleme öncesi commit mesajlarındaki AI atıf satırları (`Co-Authored-By`, `Claude-Session`) bir kerelik `git filter-branch --msg-filter` ile silindi; bundan sonra hiçbir commit'e eklenmez. Kod ağacı, yazar, tarih ve etiketler korundu, commit kimlikleri değişti. `CLAUDE.md` git dışına alındı | Kullanıcı isteği: yazar ve ortak yazar olarak yalnız Hasan görünmeli. "Geçmiş yeniden yazılmaz" kuralına tek istisna; öncesinde tam yedek alındı, yükleme doğrulanınca silindi | Kullanıcı |
| K-29 | 2026-12-13 | Faz 10 açıldı: çok biçimli doküman (OCR, Word, PowerPoint, Excel, CSV, metin, HTML; eski Office biçimleri LibreOffice ile) ve analiz (yorumlu cevap modu, doküman analizi). B1 ve B2 backlog'dan çıktı | Kullanıcı isteği: "akıllı doküman analizi" güncel dosyaların çoğunu ayırt etmeden okuyabilmeli, kaynağını gösterip yorumlayabilmeli | Kullanıcı |
| K-30 | 2026-12-13 | Her biçim bir önizleme PDF'ine çevrilir; atıf birimi önizleme sayfasıdır. Office dosyaları MuPDF'in kendi Office okuyucusuyla değil yapı okuyucularıyla (python-docx, python-pptx, openpyxl) okunup HTML → PDF dizgisiyle (PyMuPDF Story) sayfalanır | Arayüzün kaynak gösterme düzeni (`#page=N`, önizleme, sayfa metni) değişmeden her biçimde çalışır. Deneme (13 Aralık): MuPDF 1.28 DOCX'te tabloları hücre hücre düzleştirip sayfa sonlarını yok saydı, PPTX'te bütün slaytları tek sayfaya yığdı, XLSX'te metin hücrelerini kaybetti | Deneme |
| K-31 | 2026-12-13 | OCR: PyMuPDF'in gömülü Tesseract'ı + `tessdata_fast` (`tur`, `eng`; F10.3'te best'ten değişti), yalnız dil dosyaları `C:\AI\tessdata`'ya indirilir (`scripts/setup-ocr.ps1`). PDF'te OCR sayfa bazındadır ve yalnız metni olmayan/okunamayan sayfada çalışır | Ek program kurulumu yok, internetsiz. Deneme: Türkçe taranmış örnekte birebir doğru. Gerçek 4 sayfalık taramada (`edge_cases/taranmis.pdf`, 300 dpi) best 11,0 sn / 946 kelime, fast 3,4 sn / 944 kelime (%99,2 aynı metin): fast seçildi. Tesseract Windows'ta ASCII olmayan yolu ("Hasan PÖL") açamıyor; bu yüzden kullanıcı klasörü değil `C:\AI` | Deneme |
| K-32 | 2026-12-13 | Yeni bağımlılıklar: python-docx (Word), python-pptx (PowerPoint), openpyxl (Excel), Pillow (WebP vb. görüntü dönüştürme; python-pptx zaten getiriyor). Hepsi MIT/HPND, saf Python ya da tekerlekli, internetsiz çalışır | Biçimlerin yapısını (başlık, tablo, slayt, not, çalışma sayfası) kaybetmeden okumanın standart yolu | Teknik lider |
| K-33 | 2026-12-13 | Yorum ve analiz ayrı bir mod ve ayrı bir istemdir (`rag_analysis@v1`); varsayılan cevap modu ölçülmüş `rag_chat@v1` olarak kalır. Doküman analizi bölüm bölüm not çıkarıp birleştirir ve önbelleğe alınır | K-08: ölçülmüş varsayılan değişmez. Özet tipi sorular k=4 parçayla cevaplanamaz; bütün dokümanı okuyan ayrı bir yol gerekir | Teknik lider |
| K-34 | 2026-12-13 | Yorumlu mod şablonu `rag_analysis@v4`. F10.5 kapısı 8B'de geçti ("yok" 6/6, atıf %100); 3B'de "yok" 5/6 kabul edildi, arayüz yorumlu modda 8B'yi önerir | 3B'nin tek hatası (soru 60), ölçülmüş atıflı şablon v2d'nin de geçemediği soru; mod isteğe bağlı ve varsayılan değişmiyor. v1/v2 iskeleti cevaba kopyalandığı için bırakıldı (`eval/results/F10_kapi.md`) | Teknik lider |
| K-35 | 2026-12-14 | Faz 11 "Hız ve doğruluk", Faz 12 "Arayüz ve jüri vitrini" açıldı. Önce Faz 11 yapılır; arayüz önerileri bu yüzden 11 değil 12 numarayı aldı | Kullanıcının asıl şikâyeti yavaşlık (yükleme, analiz, cevap). Jüri önünde 5 dakikalık analiz cilayla kapatılamaz. Faz 12 ekranları Faz 11'in yeni bilgilerini (analiz durumu, süreler, anlık iş durumu) kullanıyor; arayüz önce yapılsaydı yeniden yapılırdı. Doğruluk deneyleri kapı ölçümü istediği için uzun sürer, erken başlamalı | Kullanıcı + teknik lider |
| K-36 | 2026-12-14 | Embedding Ollama'da (`embeddinggemma`) kalır. llama.cpp `--embedding` yolu (`ADA_EMBEDDING_BACKEND=llamacpp`) kodda seçenek olarak durur, varsayılan değildir | F11.1: llama.cpp 5 kat hızlı (672 parça 14,3 → 2,9 sn) ama modelin tam hâli Ollama'nın eksik katmanlı hâlinden farklı vektör veriyor. Dense R@4 0,93 (kapı ✘); hibritle R@4 0,95 ama 3B 87/114, "yok" 4/6 (kapı ✘). `eval/results/F11_hiz.md` | Ölçüm |
| K-37 | 2026-12-14 | Arayüz iş durumunu SSE akışı yerine, yalnız sürmekte olan bir iş varken 400 ms aralıkla yoklar (iş yokken hiç sormaz). F11.3'ün "SSE" ifadesinden sapma | Bekleme süresi (arayüzün "Hazır"ı görmesi) ölçüte göre önemli olan; 400 ms'lik yoklama gecikmeyi 1–3 sn'den ≤ 0,4 sn'ye indiriyor. SSE, iş listesi için ikinci bir akış uç noktası ve yeniden bağlanma mantığı ister; kazanç en çok 0,4 sn. H2 ölçümü (Word → Hazır 2,31 sn) hedefi geçiyor | Teknik lider |
| K-38 | 2026-12-14 | Ollama bağlamı `num_ctx` 4096 → 8192; analiz bölüm notu şablonu `doc_notes@v1` → `doc_notes@v2` (kısa notlar). Bölümlerin eşzamanlı üretimi ve notların arayüze akışı yapılmadı (F11.4 tanımından sapma) | Analiz 112 s. 298 → 122 sn, 28 s. 94 → 51 sn (H4 ✔); atıfların %100'ü geçerli, kapsam 0,225 → 0,425; hakem ESIT. Sohbet kapısı geçti (3B 90/114, 8B 98/114, "yok" 6/6; 3B'nin 63 cevabı aynı). Paralellik `OLLAMA_NUM_PARALLEL` ile kullanıcının Ollama kurulumunu değiştirirdi ve 6 GB VRAM'de gerekmedi (`eval/results/F11_hiz.md`) | Ölçüm |
| K-39 | 2026-12-14 | Uygulama içi kaynak paneli (F12.1) PDF'i tarayıcının kendi görüntüleyicisiyle gösterir (`iframe`, `blob:…#page=N`); pdf.js eklenmedi | Sayfaya gitme, yakınlaştırma ve arama tarayıcıda zaten var; pdf.js kütüphanesi ve işçi dosyası birkaç yüz KB ekler ve yeni bir bağımlılıktır; F12.6'nın 300 KB (gzip) ilk JS bütçesini zorlar. Alıntılanan parça panelde metin olarak, sayfanın üstünde gösterilir; PDF içinde vurgulama yapılmaz (bilinçli eksik) | Teknik lider |
| K-40 | 2026-12-14 | F11.7 deneylerinden hiçbiri varsayılan olmadı: (a) komşu parça (`ADA_CONTEXT_NEIGHBORS`, varsayılan 0, kodda seçenek), (b) structure 700/70, (c) `bge-m3` ve `qwen3-embedding:0.6b`. (d) yeniden sıralayıcı yapılmadı | (a) 3B +2 ama ilk token 457 → 802 ms (H7 ✘), devam 9 → 6; (b) 63'lük sette 90 → 86, yanlış "yok" 4 → 8; (c) `bge-m3` R@4 0,93 (✘), `qwen3` + talimat "yok" 5/6 (✘); (d) H7'ye kalan pay ~140 ms, yeni PyTorch bağımlılığı ve VRAM paylaşımı; R@8 0,98, hataların çoğu üretimde (`eval/results/F11_dogruluk.md`) | Ölçüm |
| K-41 | 2026-12-16 | Faz 13 açıldı: hocanın 116 senaryoluk ÇÜ mevzuat testi (B9). Yalnız `ministral-3:8b` denenir; mevzuat PDF'leri depoya girmez, `manifest.csv` girer | Teslim 28 Aralık 2026. 8B önceki ölçümde en yüksek puanlı model (98/114); tek model süreyi korur (kullanıcı kararı). PDF'ler üniversitenin sitesinden yeniden indirilebilir, özet (SHA-256) sürüm değişikliğini gösterir |
| K-42 | 2026-12-16 | F13.6: mevzuat ayarları **ayrı takım** olarak durur (`.env.example`), varsayılanlar değişmez: `article` 1200/100 parçalama, `embeddinggemma` önekleri + belge/madde başlığı, yürürlükten kalkmış belge filtresi, 8B'ye 12 parça, `rag_chat@v3`. Takım yalnız 8B ile mevzuat testinde kullanılır | 82 geliştirme sorusu 37,0 → 67,0. Arama kapısı geçti (R@4 0,95 → 1,00) ama üretim kapısı geçmedi: 3B 90 → 84 ve "yok" 5/6; 8B 98 → 105 ama "yok" 4/6 ve çok biçimli set 62 → 56. Parçalama bütün kütüphanede ortak olduğundan yalnız 8B'ye açılamaz (`eval/results/F13_6_iyilestirme.md`) | Ölçüm |
| K-43 | 2026-12-16 | 8B'nin GPU katman sayısı elle verilebilir (`ADA_OLLAMA_8B_NUM_GPU`, varsayılan boş: Ollama karar verir). RTX 4050 Laptop için önerilen 24 | Ollama 8B'nin %54'ünü GPU'ya koyuyor (7,8 token/sn). 24 katman 12 token/sn ve ~1,1 GB boş bellek; 28 katman 15,9 ama uzun koşuda CUDA belleği taştı | Ölçüm |
| K-44 | 2026-12-17 | Faz 14 açıldı. 8B, `Ministral-3-8B-Instruct-2512-IQ4_XS.gguf` ile mevcut llama-server derlemesinde çalışır; varsayılan model 8B olur; embedding CPU'ya alınır | Ollama'daki 6,0 GB'lık sürüm 6 GB karta sığmıyor, modelin yarısı CPU'da çalışıyordu (7,8–15,9 token/sn). Yeni program bağımlılığı yok; dosya yoksa ya da açılmazsa Ollama sürümü kullanılır |
| K-45 | 2026-12-17 | Arama varsayılanı `rerank`: dense + BM25 adayları `bge-reranker-v2-m3` ile yeniden sıralanır; parçalama `article` 1200/100. K-40(d) ve K-42'nin "varsayılan olmaz" kararının yerine geçer | Referans alıntısı isabeti (9500 karakter) sıralayıcısız 0,71, sıralayıcıyla 0,81. Sıralayıcı GGUF olarak aynı llama-server ile çalışır; K-40'taki PyTorch bağımlılığı itirazı kalkar |
| K-46 | 2026-12-17 | Arayüz: sıcaklık 0, "kaynağa sadık" kip ve bütün hazır dokümanlar varsayılan | Ölçülen sistemle kullanıcının gördüğü sistem aynı olmalı. Boş kapsam, kullanıcı fark etmeden belgesiz cevap üretiyordu |
| K-47 | 2026-12-17 | (a) Her model kendi en iyi ayarıyla çalışır: 8B `rag_chat@v4` + 9500 karakter; 3B `rag_chat@v2d` + 4 parça; BİLGE `rag_base@v1`. Kapı (§5.4) artık model model bakılır: yeni ayar o modelin üretim puanını düşüremez, sohbet modellerinde "yok" 6/6 olmalı. (b) Cevap gösterilmeden alıntılar ve hesaplar kodla denetlenir; uydurma alıntı ya da yanlış hesap varsa cevap bir kez yeniden yazdırılır, ikinci denemede de bütün alıntılar uydurmaysa "Bu bilgi dokümanda yok." denir; yanlış kaynak numarası düzeltilir. (c) Aynı sözü yineleyen üretim durdurulur; resmî belge (onay yazısı, diploma…) hazırlama isteğinde model ayrıca uyarılır | 3B, Ollama'da çıktı dilbilgisi olmadan v4'ün biçimini tutamadı ("yok" 0/6); v2d ile 90 → 101. 8B 98 → 111, "yok" 6/6. Alıntıların ~%14'ünde kaynak numarası yanlıştı; mevzuat koşusunda bir cevap sonsuz "---" döngüsüne girdi, döngü engellenince sahte onay yazısı yazdı |
| K-48 | 2026-12-17 | Embedding sorguda CPU'da kalır (K-44); belge yüklenirken geçici olarak GPU'ya alınır (`ADA_EMBED_BULK_GPU`, varsayılan açık), 15 sn boşta kalınca CPU'ya döner, GPU hatasında CPU ile sürer | CPU'da 4,7, GPU'da 57 parça/sn; vektörler neredeyse aynı (benzerlik ≥ 0,9999), varsayılan aramanın bütün kapı puanları aynı. 8B + sıralayıcı yüklüyken 5,87/6,14 GB, üretim hızı düşmedi. 53 belge 350 → 42 sn, 112 sayfa 23,3 → 5,9 sn |
| K-49 | 2026-12-21 | Faz 15 açıldı (arayüzün son hâli). Yazı kutusu mesajların kaydırma kutusundan çıktı; kaynak kartları, dayanak ve arama ayrıntısı varsayılan kapalı (F12.2'nin "kartlar varsayılan görünür" kararının yerine geçer); boş sohbetin öneri kartları (F12.4) kalktı; yapay zekâ uyarısı yazı kutusunun altına indi. Yeni bağımlılık yok | Kullanıcı geri bildirimi: kanıt alanı cevabı bastırıyordu (kapalıyken 264 px), mesajlar yazı kutusunun altından görünüyordu. `sticky` kutu, altındaki boşluğu örtemez; ayrı satır bu hatayı yapısal olarak yok eder |
| K-50 | 2026-12-21 | Uygulamanın adı PÖL. Logolar `frontend/public/` kökünden olduğu gibi sunulur; `pol-logo.png` (528 KB) derlemenin 250 KB görsel sınırının ölçtüğü `assets/` klasöründe değildir. Boş sohbetin cam küresi ve "ne öğrenmek istersin?" başlığı, "Made By" imzasının sayfa altındaki yeri (F15.1) kalktı | Kullanıcı isteği: logo dosyaları değiştirilmesin. Uygulama yerelde çalıştığı için boyut açılışı yavaşlatmaz |
| K-51 | 2026-12-24 | Kenar menüsünde Sohbetler alanın %60'ına kadar büyür (önce %46); Kütüphane'nin korunan temel yüksekliği iki doküman satırıdır (152 px, önce dört satır 252 px). F15.7'nin "Kütüphane'de en az 4 doküman" ölçütünün yerine geçer. Yeni bağımlılık yok | Kullanıcı isteği: sohbet bölümü büyüsün, Kütüphane ona göre küçülsün. Doküman seçimi yazı kutusundaki "Kütüphaneden seç" ile de yapılabildiği için kenar menüsündeki liste kısalabilir; liste kendi içinde kaydığı için doküman kaybolmaz |
| K-52 | 2026-12-24 | Faz 16 açıldı. Tablo soruları için satırlar SQLite'a yazılır; model SQL yazmaz, yalnız işlem, sütun ve filtre seçer, sorguyu kod kurar. Büyük tablonun satırları vektöre çevrilmez, önizlemesi ilk 1000 satırdır. Yeni bağımlılık yok | 8B'nin serbest SQL'i 10 soruda 5 doğru verdi (boş hücreyi en sık hata saydı, sayım yerine liste döndürdü). Satırların hepsi vektör olsaydı 13.507 parça, kütüphanenin yaklaşık %88'i olurdu ve yükleme ~7 dk sürerdi |
| K-53 | 2026-12-24 | Faz 17 açıldı: marka rengi Çukurova yeşilinden karadelik fotoğrafının bakır tonlarına geçti (`#8F4512` ve 50–900), arka plan `karadelik.webp`, logolar ve kısayol simgesi yenilendi. Yerleşim, cam bileşenleri ve 4 px bulanıklık aynı. Yeşil yalnız "hazır / geçti" durumlarında ve üniversite ambleminde kalır. K-50'nin "logo dosyaları değişmez" kuralı bu yenileme için geçersizdir. Yeni bağımlılık yok | Kullanıcı isteği. Fotoğraf örtüsü yeni resme göre ayarlandı (0,85/0,70 → 0,62/0,76): sol taraf zaten karanlık, sağdaki beyaz halka ise yazı kontrastını düşürüyordu | Hasan |
| K-54 | 2026-12-24 | Arka plan fotoğrafı daha keskin sürümüyle (1672×941) değişti, bulanıklık 4 px → 1,5 px. K-53'ün "bulanıklık aynı" kaydının ve F17.1'in 4 px ölçütünün yerine geçer | 0, 1,5 ve 4 px yan yana denendi: 4 px'te fotoğrafın ayrıntısı kayboluyor, 0 px'te keskin kıvrımlar boş sohbet yazılarının arkasında dikkat dağıtıyor | Hasan |
| K-55 | 2026-12-24 | Arka plan fotoğrafı 2944×1752 sürümüyle değişti, bulanıklık tümüyle kalktı; örtünün sağ ucu 0,76 → 0,78. K-54'ün "1,5 px" kararının yerine geçer. Özgün dosya artık `karadelik.jpg` (`karadelik.png` silindi) | Kullanıcı isteği. Fotoğraf artık 1920×1080 ekrandan büyük olduğu için bulanıklık olmadan da net. 0,76 örtüde 1920 px genişlikte satır içi atıf numarasının kontrastı 4,45:1'e düştü; 0,78 ile 4,53:1 | Hasan |
| K-56 | 2026-12-25 | Faz 18 açıldı: 116 senaryo baştan sorulur, kod teslime kadar dondurulur. Arama, istem ve model ayarı değişmez; yalnız çökme gibi ciddi bir hata düzeltilir. Saklı 33 soru bu koşuda da puanlanır, ama 17 Aralık'ta bir kez puanlandıkları için artık "hiç görülmemiş" sayılmaz | Teslime üç gün var. Son ölçümden sonra kod değişti; F13.6 da iyileştirmeyi 25 Aralık'ta durduruyordu. Bilinen zayıf cevaplar düzeltilmez, sonuçta açıkça yazılır | Hasan |
| K-57 | 2026-12-25 | Testin teslimi 28 Aralık'tan ileri alındı; yeni tarih henüz yazılmadı. K-41 ve K-56'daki tarihin yerine geçer. Teslim tablosunun Notlar sütunu yalnız puanın neden kırıldığını yazar | Kullanıcı bildirdi | Hasan |
| K-58 | 2026-12-25 | Faz 19 açıldı: tez, `docs/tez/TEZ_FAZLARI.md` çerçevesiyle yazılır. Bu dosyadaki fazlar ve ILERLEME çalışma kaydı olarak değişmeden kalır. Streamlit sürümü teze girmez, BİLGE karşılaştırma modeli olarak kalır; denenip seçilmeyen yöntemler yalnız karşılaştırma tablosunda geçer | Fazlar işin yapılış sırasını anlatıyor ve geri alınmış kararlar içeriyor; tez son hâli konu sırasıyla anlatmalı | Hasan |
| K-59 | 2026-12-25 | K-56'daki kod dondurma, yalnız Laboratuvar → Ölçümler ekranının metni için aşıldı. Arama, istem, model ayarı ve ham deney kaydı (`experiments.csv`) değişmez | Ekran demoda ve tez görüntülerinde görünecek; v1 karşılaştırması tezden çıktı (K-58) | Hasan |
| K-60 | 2026-12-25 | F18.4 daraldı: yalnız 24 soruluk puan kontrolü yapılır (dosyadaki "Referans doğru mu?" sütunuyla o 24 referans da görülür). 15 referansın ayrı kontrolü yapılmaz; P29 danışmana sorulmaz, puansız kalır ve sınırlılık olarak yazılır | Kullanıcı kararı: şu anki hâli yeterli | Hasan |
| K-61 | 2026-12-27 | Mevzuat testinin ana sonucu yazarın 115 puanıdır (71,1). Önceki puanlar "ön puan" (70,1) olarak saklanır; eski koşularla karşılaştırma onlarla yapılır. "Ön puanları görmeden" yalnız 24 soru için yazılır | Hasan kalan 91 soruyu da puanladı | Hasan |
| K-62 | 2026-12-27 | Tez için dokuz skill proje kapsamında `.claude/skills` klasörüne, betikleri için ayrı bir Python ortamı `.claude/tez-venv` klasörüne kuruldu. `.claude/` ve `skills-lock.json` git dışında; kaynak ve commit'ler `docs/tez/SKILL_KURULUMU.md`'de | Üçüncü taraf ajan dosyaları depoya girmesin (K-28 ile aynı yaklaşım), uygulamanın ortamı değişmesin | Hasan (kurulum), ajan (seçim) |
| K-63 | 2026-12-27 | Tezin başlığı: "Akıllı Doküman Analizi: Yerel Dil Modelleriyle Kaynak Gösteren Soru-Cevap Sistemi". Danışman onayı bekleniyor; bölümde kayıtlı başka bir ad varsa o geçerli | Yerel çalışma ve kaynak gösterme başlıkta görünsün. "Türkçe" kapsamı özet ve girişte, "PÖL" yalnız uygulama adı olarak metinde geçer | Hasan |
