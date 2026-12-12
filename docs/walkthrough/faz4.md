# Faz 4 anlatımı: API katmanı

Faz 1–3'te yazılan her şey (PDF işleme, arama, modeller, sohbet servisi) Python fonksiyonlarıydı; onları yalnız Python kodu çağırabiliyordu. Bu fazda bunların önüne bir **HTTP API** kondu. Artık tarayıcıdaki arayüz (Faz 5–7) ya da `curl` gibi herhangi bir program, "bu PDF'i yükle", "şu soruyu sor" diye istek gönderebiliyor. Cevaplar kelime kelime akış hâlinde geliyor. Ayrıca v1'in sohbetleri ve dokümanları v2'ye taşındı.

## 1. Katmandaki yeri
```
Tarayıcı ──HTTP──► app/api (rotalar)  ──►  app/services (iş akışları)  ──►  rag / llm / storage
```
Bu katman **iş yapmaz**. İsteği doğrular, ilgili servise iletir ve sonucu JSON'a çevirir. Örneğin "soru sor" ucu kendi başına arama yapmaz; Faz 3'teki `ChatService.ask()`'i çağırır. Bu sayede ölçüm betikleri (eval) ile arayüz yine aynı kodu kullanıyor.

Kullanılan çatı **FastAPI**. Bir rota şöyle görünüyor:
```python
@router.get("/documents/{document_id}", response_model=DocumentOut)
def get_document(document_id: str, services: ServicesDep) -> DocumentOut:
    return DocumentOut.of(services.ingestion.get(document_id), services.ingestion.index_version)
```
- `@router.get(...)`: "bu adrese GET isteği gelince bu fonksiyonu çalıştır".
- `document_id: str`: adresteki `{document_id}` parçası fonksiyona parametre olarak gelir.
- `services: ServicesDep`: FastAPI servisleri fonksiyona kendisi verir (buna **bağımlılık enjeksiyonu** denir).
- `response_model=DocumentOut`: dönen verinin biçimi. FastAPI bu modellerden otomatik bir belge üretir (aşağıda `/docs`).

## 2. Uygulamanın açılıp kapanması: `app/main.py` ve `services/container.py`
`create_app()` uygulamayı kuran fonksiyondur (**fabrika**). Uygulamanın bir **yaşam döngüsü** var:
- **Açılışta:** günlük (log) ayarlanır, bütün servisler bir kez kurulur (`build_services`), önceki çalışmadan yarım kalan dokümanlar ve yükleme işleri temizlenir, BİLGE için "boşta mı?" zamanlayıcısı başlar.
- **Kapanışta:** zamanlayıcı durur, yükleme kuyruğu durur, uygulamanın kendi açtığı llama-server kapatılır, veritabanı bağlantıları bırakılır.

`Services` sınıfı bütün servisleri tek yerde tutan bir **kap**tır. Önemli ayrıntı: hepsi **tek bir SQLite motorunu** paylaşıyor. Faz 3'e kadar her servis kendi bağlantısını açıyor ve kimse kapatmıyordu; testlerde "kapatılmamış veritabanı" uyarıları bundandı. Artık uygulamada motor tek ve kapanışta bırakılıyor. Testler için de kök `conftest.py`'ye her testin açtığı motorları kapatan bir fikstür eklendi.

## 3. Hatalar tek biçimde: `app/api/errors.py`
Ne olursa olsun hata yanıtı hep aynı üç alanı taşır:
```json
{ "code": "PDF_ENCRYPTED", "message": "Bu PDF parolalı. Parolasız bir kopyasını kaydedip onu yükle.", "detail": "..." }
```
- `code`: arayüz bu koda bakarak karar verir (ör. `OLLAMA_UNAVAILABLE` → "Ollama kapalı" bandını göster).
- `message`: Faz 1'de yazılan Türkçe mesaj, kullanıcıya olduğu gibi gösterilir.
- `detail`: teknik ayrıntı. **Beklenmeyen** hatalarda (programdaki bir hata) ayrıntı yanıta yazılmaz, yalnız günlüğe gider; kullanıcı iç ayrıntıyı görmez.

Eksik ya da yanlış alanlı istek `VALIDATION_ERROR`, olmayan adres `NOT_FOUND` olur. Her isteğin bir satırı günlüğe düşer: `POST /api/conversations/…/messages -> 200 (2502 ms)`.

## 4. Uçlar (PLAN §4.6)
| Uç | İş |
|---|---|
| `GET /api/health` | Veritabanı, Ollama, BİLGE sunucusu ayakta mı; indeks güncel mi |
| `GET /api/models` · `POST /api/models/{id}/activate` | 3 modelin durumu (hazır / yükleniyor / kapalı / kurulu değil), modeli önceden yükleme |
| `POST /api/documents` | PDF yükleme (birden fazla), her dosya için bir **iş** döner |
| `GET /api/jobs/{id}/events` | Yükleme ilerlemesi (akış) |
| `GET/DELETE /api/documents/{id}` · `…/pages` · `…/chunks` · `…/file` | Ayrıntı, silme, sayfa metni, parçalar, PDF'in kendisi |
| `POST /api/search` | Laboratuvar: arama sıraları, skorlar, istem önizlemesi |
| `GET/POST/PATCH/DELETE /api/conversations…` · `…/export` | Sohbetler, yeniden adlandırma, kapsam, .md indirme |
| `POST /api/conversations/{id}/messages` | Soru sor, cevabı akış olarak al |
| `GET /api/logs/export.csv` | Sorgu kaydı (Excel) |

**Deneme:** `scripts\dev-backend.ps1` çalıştırıp tarayıcıda http://127.0.0.1:8000/docs aç. Bu sayfa FastAPI'nin otomatik ürettiği belgedir: her ucu görür, "Try it out" ile doğrudan deneyebilirsin. Faz 5'te frontend'in TypeScript tipleri de bu belgeden (`/openapi.json`) üretilecek.

## 5. Cevabın akması: SSE (`app/api/sse.py`)
ChatGPT'deki gibi cevabın kelime kelime gelmesi için **SSE** (Server-Sent Events) kullanılıyor. SSE, sunucudan tarayıcıya giden tek yönlü bir metin akışıdır. Her olay iki satırdır ve boş satırla biter:
```
event: token
data: {"type": "token", "text": "Risk, "}
```
Bir sorunun olay sırası: `status` (gerekirse, ör. "BİLGE yükleniyor…") → `meta` (arama metni, kaynaklar) → `token`, `token`, … → `done` (mesaj numarası, durum, atıflar, süreler). Hata olursa `done` yerine `error` gelir.

**Zor kısım:** `ChatService.ask()` model cevabını **bekleyerek** çalışır. Sunucu ise aynı anda birçok isteğe bakabilmek için hiç beklememesi gereken bir olay döngüsüyle (asyncio) çalışır. Çözüm: soru ayrı bir **iş parçacığında** (thread) işlenir, olaylar bir **kuyruk** üzerinden akışa aktarılır. Kısaca: arka planda bir çalışan cevabı üretip kutuya atıyor, ön tarafta biri kutudan alıp tarayıcıya gönderiyor.

**Durdurma:** Kullanıcı "Durdur"a basınca ya da sekmeyi kapatınca bağlantı kopar. Akış hangi sebeple kapanırsa kapansın bir `cancel` işareti kurulur. Model bir sonraki kelimede durur ve yarım cevap `stopped` olarak kaydedilir. Gerçek sunucuda denendi: 2,5 saniyede kesilen bir cevap, kesmeden yaklaşık 13 ms sonra durdu ve yarım hâliyle kaydedildi.

Ayrıca 15 saniye boyunca hiç olay yoksa (ör. 8B modeli ilk kez yükleniyor) `: keep-alive` satırı gönderilir. İki noktayla başlayan satırı tarayıcı yok sayar; bağlantı canlı kalır.

## 6. Yükleme kuyruğu: `services/jobs.py`
112 sayfalık bir PDF'i işlemek ~15 saniye sürer. Bu sürede HTTP isteğini bekletmek kötü bir deneyim olur. Bu yüzden:
1. `POST /api/documents` dosyayı alır, her dosya için veritabanına bir **iş** satırı açar ve hemen `202` ile döner.
2. Tek bir **işçi** iş parçacığı işleri geldiği sırayla tek tek işler. Neden tek? Embedding GPU'da çalışıyor; iki PDF'i aynı anda işlemek hızlandırmaz, sadece belleği zorlar.
3. Arayüz `GET /api/jobs/{id}/events` akışından ilerlemeyi izler ("sayfa 47 / 112"). Akış, işin durumuna 0,2 saniyede bir bakar ve durum değiştikçe olay gönderir.

v1'de bozuk bir dosya, aynı anda seçilen diğer dosyaların da yüklenmesini durduruyordu. Burada her dosyanın kendi işi var: PDF olmayan dosya ya da şifreli PDF kendi hata mesajıyla "başarısız" olur, diğerleri yüklenmeye devam eder.

## 7. Laboratuvar araması: `services/search.py`
Jüriye "arama nasıl çalışıyor?" sorusunu göstermek için. Bir sorgu için üç yöntemin (yoğun/dense, BM25, hibrit) sıralarını, skorlarını ve sürelerini yan yana verir. Uygulamanın gerçekten kullandığı yöntemle (şu an dense) modele gidecek parçaları ve seçilen modelin istemini (önizleme) de gösterir. Model çağrılmaz, yani hızlıdır. v1'deki "Arama Denemesi" sekmesinin yerini alacak (Faz 7).

## 8. v1 verisinin taşınması: `services/migration.py`
`python -m app.cli migrate-v1` komutu:
- v1'in PDF kopyalarını (`Veri/dokumanlar/`) v2'de baştan işler. Dosyaların gerçek adları v1'in vektör veritabanından okunur. Bu veritabanı **salt okunur** açılır ve v1 klasörüne hiçbir şey yazılmaz: v1 Faz 9'a kadar çalışır kalmalı. Göçten önce ve sonra dosyaların özetleri karşılaştırıldı, aynı çıktılar.
- v1 sohbetlerini (`Veri/sohbetler/*.json`) SQLite'a yazar. Cevabın durumu ("yok" mu, cevaplandı mı) v2'nin kurallarıyla belirlenir; kaynaklar v2'deki dokümanlara bağlanır.
- Komut tekrar çalıştırılabilir: zaten taşınmış olanı atlar.

Gerçek veriyle çalıştırıldı: 1 PDF (168 parça, v1 ile aynı) ve 2 sohbet (8 mesaj) taşındı.

## 9. Sorgu kaydı: `services/query_log.py`
Her soru veritabanına ayrıntılı bir satır olarak yazılıyor (Faz 3). Bu uç onu Excel'in Türkçe ayarlarıyla açılacak bir CSV'ye çeviriyor: ayraç `;`, ondalık virgül, Türkçe karakterler için UTF-8 BOM, tarih yerel saatle. Dosya Excel'de gerçekten açılarak denendi. Bir incelik: `-`, `=`, `+` ya da `@` ile başlayan hücreyi Excel formül sanar (ör. "- madde 1" diye başlayan bir cevap `#AD?` hatası verir). Bu yüzden böyle hücrelerin başına bir boşluk eklenir.

## 10. Testler: `backend/tests/api/`
- **TestClient**, uygulamayı gerçek bir sunucu açmadan çalıştırır ve istek gönderir. Model ile embedding **sahte**; veritabanı, Chroma, arama, şablonlar **gerçek**. Testler geçici bir klasörde çalışır.
- **Kopma testi:** "istemci 5. kelimede bağlantıyı kesti" durumunu sınamak için uygulama, sunucunun onu çağırdığı en alt düzeyden (ASGI) elle çağrılıyor. Starlette kopmayı iki farklı yoldan bildirebiliyor; ikisi de ayrı ayrı test ediliyor.
- API katmanında kapsam %88–100, `app` genelinde %93.

## 11. Bu fazda bulunan iki eski hata
Testler yalnız yeni kodu değil, eski kodu da sınıyor. Bu fazda iki eski hata yakalandı:
1. **PDF olmayan dosya PDF sanılıyordu (Faz 1 okuyucusu).** PyMuPDF'e "bu bir PDF" desek bile, dosyanın içeriği HTML ise onu yine açıyor. Uzantısı `.pdf` olan bir web sayfası 1 sayfalık doküman olarak kabul ediliyordu. Artık okuyucu `is_pdf` denetimi yapıyor.
2. **Saatler 3 saat kayabilirdi (Faz 1 şeması).** SQLite zamanı saat dilimi bilgisi olmadan saklıyor. API zamanı "UTC" etiketi olmadan gönderince tarayıcı onu Türkiye saati sanacaktı; sohbetlerin "Bugün / Dün" grupları gece yarısına yakın yanlış olurdu. Artık zaman okunurken UTC etiketi geri takılıyor (`UtcDateTime`).

Ders: Bir katman kendi başına doğru görünebilir. Hatalar çoğu zaman iki katmanın birleştiği yerde, gerçek kullanım denenince ortaya çıkar.

## 12. Jüri sorabilir
- **"Neden WebSocket değil de SSE?"** Cevap tek yönlü akıyor (sunucu → tarayıcı). SSE düz HTTP'dir, kurulumu basittir ve tarayıcıda hazır desteği var. Durdurmak için bağlantıyı kesmek yeterli.
- **"Aynı anda iki kişi soru sorarsa?"** Her soru kendi iş parçacığında işlenir. GPU'da tek model olduğu için cevaplar sırayla üretilir ama sunucu kilitlenmez. Uygulama zaten tek kullanıcılı ve yerel (PLAN §2).
- **"Yükleme sırasında uygulama kapanırsa?"** Yarım doküman açılışta temizlenir. Yarım iş "Uygulama kapandığı için yarım kaldı, dosyayı yeniden yükle" mesajıyla işaretlenir. Kütüphanede yarım kayıt kalmaz.
- **"API'nin doğru çalıştığını nereden biliyorsun?"** 44 API testi (toplam 236 test), %93 kapsam ve gerçek sunucuda `curl` ile yapılan uçtan uca deneme: yükleme ilerlemesi, cevap akışı ve bağlantı kesince durma.
