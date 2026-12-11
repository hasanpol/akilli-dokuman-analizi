# Faz 1 anlatımı: Backend çekirdeği ve doküman işleme

Bu fazda v1'deki "PDF yükle → parçala → vektöre çevir → kütüphaneye koy" işi, katmanlara ayrılarak ve testlerle yeniden yazıldı. Henüz arayüz yok, soru-cevap da yok. Bunlar sonraki fazlarda bu temelin üstüne kurulacak.

Kod `backend/app/` altında. Klasörler katmanlara göre ayrıldı. Her katman yalnız altındakini kullanır:

```
core/       ayarlar, hata türleri, günlük        (herkes kullanır)
rag/        PDF okuma, parçalama, embedding      (FastAPI'yi bilmez)
storage/    SQLite, Chroma, PDF dosyaları         (veriyi saklar)
services/   kullanım senaryoları: "PDF yükle"     (yukarıdakileri birleştirir)
```

## 1. Ayarlar: `core/config.py`
v1'de ayarlar `rag.py`'nin başında sabit değişkenlerdi (`PARCA_BOYUTU = 500` gibi). Klasör yolları da göreliydi: uygulama başka bir klasörden başlatılınca `Veri/` bulunamıyordu.
Şimdi bütün ayarlar tek bir `Settings` sınıfında duruyor. Her ayarın bir varsayılanı var (v1'in ölçülmüş değerleri). İstenirse kökteki `.env` dosyasından `ADA_` önekiyle değiştirilir, örneğin `ADA_CHUNK_SIZE=800`.

```python
class Settings(BaseSettings):
    chunk_size: int = 500        # v1'deki PARCA_BOYUTU
    embedding_model: str = "embeddinggemma"
```

`pydantic-settings` kütüphanesi `.env`'i okur ve tipleri kontrol eder: `ADA_CHUNK_SIZE=abc` yazılırsa uygulama başlarken açık bir hata verir. Bütün yollar proje köküne göre mutlak hesaplanıyor.

## 2. Hatalar: `core/errors.py`
v1'de bozuk bir PDF yüklenince ekranda kırmızı bir İngilizce Python hatası (`FileDataError`) çıkıyordu. Şimdi her hata durumunun kendi sınıfı var. Her sınıfta bir kod, bir HTTP durumu ve kullanıcıya gösterilecek Türkçe bir mesaj bulunuyor:

```python
class PdfEncryptedError(AppError):
    code = "PDF_ENCRYPTED"
    http_status = 422
    default_message = "Bu PDF parolalı. Parolasız bir kopyasını kaydedip onu yükle."
```

Mesajlar v1'den birebir taşındı. `map_ollama_error`, Ollama'dan gelen teknik hatayı bunlardan birine çevirir. "Bağlantı reddedildi" hatası "Ollama çalışmıyor" olur; 404 hatası da "Model eksik: `ollama pull embeddinggemma` çalıştır" olur.

## 3. PDF'ten parçalara: `rag/ingestion/`
v1'in `pdf_oku` ve `parcala` fonksiyonları dört küçük dosyaya ayrıldı:
- **`loader.py`:** PDF'i sayfa sayfa okur. Üç kötü durumu ayırt eder: dosya PDF değil, parola korumalı ya da metinsiz (taranmış).
- **`cleaner.py`:** Metin temizliği. Varsayılan `none`, yani v1 gibi hiç dokunmaz. `basic` modu satır sonundaki tireyle bölünmüş kelimeleri birleştirir ve fazla boşlukları siler. Hangisinin daha iyi olduğuna Faz 2'deki ölçüm karar verecek.
- **`chunker.py`:** 500 karakterlik, 50 karakter örtüşen parçalar (v1 ile aynı). `Chunker` bir **arayüz** (Protocol): "parçalayıcı dediğin `split` metodu olan şeydir" der. Faz 2'de başka bir parçalayıcı denemek için yalnızca yeni bir sınıf yazmak yeterli.
- **`fingerprint.py`:** PDF baytlarının SHA-256 özetinin ilk 16 karakteri. Aynı dosya her zaman aynı izi verir, böylece aynı PDF iki kez eklenmez.

**Kanıt:** deneme.pdf 18 parçaya, İSG kanunu 168 parçaya bölünüyor; v1'de de böyleydi.

`Page` ve `Chunk` sınıfları `@dataclass(frozen=True)` ile yazıldı. `dataclass`, "bu sınıf yalnızca veri taşır" demenin kısa yolu. `frozen=True` ise nesne oluştuktan sonra değiştirilemesin demek; böylece bir parçanın sayfa numarası yanlışlıkla bozulamaz.

## 4. Saklama: `storage/`
v1'de kütüphane listesi her seferinde Chroma'daki bütün parçaların etiketleri taranarak çıkarılıyordu. Sohbetler ayrı ayrı JSON dosyalarında, kayıtlar ise Excel açıkken yazılamayan bir CSV'de tutuluyordu.
- **`db.py` + `models.py`:** SQLite veritabanı (`data/app.db`). Tablolar: `documents`, `conversations`, `messages`, `query_logs`, `ingestion_jobs`, `meta`. SQLAlchemy ile her tablo bir Python sınıfı oluyor; SQL'i elle yazmıyoruz.
- **`repositories/`:** Tabloya erişen küçük sınıflar (`DocumentRepository.list()`, `.create()` …). Servisler SQL bilmez, bu sınıfları çağırır.
- **`file_store.py`:** PDF'leri `data/documents/<parmak_izi>.pdf` olarak saklar. İzin biçimi kontrol edilir: `../../Windows` gibi bir kimlik reddedilir (güvenlik).
- **`vector_store.py`:** Chroma'yı LangChain sarmalayıcısı olmadan doğrudan kullanır. Mesafe türü açıkça `l2` (v1 ile aynı). Chroma'nın internete kullanım bilgisi göndermesi (telemetri) kapalı.

Kodda sık geçen `with ... :` yapısı "bu bloğa girerken aç, çıkarken (hata olsa bile) kapat" demek. Veritabanı oturumları böyle açılıp kapanıyor.

## 5. Embedding: `rag/embedding/`
`OllamaEmbedder`, metni `embeddinggemma` ile 768 sayılık bir vektöre çevirir. v1'in kullandığı LangChain sınıfı arka planda aynı Ollama çağrısını yapıyordu. İkisi yan yana denendi: vektörler **birebir aynı** çıktı (fark 0,0). Eklenenler:
- **Paketleme:** Parçalar 32'şerlik gruplarla gönderilir. v1'de 112 sayfalık PDF'in 672 parçası tek istekte gidiyordu ve Ollama çöküyordu.
- **Önekler:** Sorgu ve doküman için ayrı önek seçeneği. Varsayılan kapalı; Faz 2'de ölçülecek.
- **CPU modu:** `ADA_EMBED_NUM_GPU=0`. BİLGE ekran kartını doldurursa embedding CPU'da çalışabilir.

## 6. Hepsini birleştiren servis: `services/ingestion.py`
`IngestionService.ingest(pdf_baytlari, dosya_adi, ilerleme)` şu sırayla çalışır:
1. Parmak izi hesaplanır. Doküman zaten varsa "Bu doküman zaten kütüphanede." hatası verilir.
2. PDF okunur, temizlenir, parçalanır. **Buraya kadar hiçbir şey kaydedilmez**, bu yüzden bozuk ya da şifreli dosya iz bırakmaz.
3. Veritabanına "processing" (işleniyor) satırı açılır. Parçalar 32'şer 32'şer vektöre çevrilip Chroma'ya yazılır. Her paketten sonra ilerleme bildirilir: `(0.45, "sayfa 12 / 28")`. Faz 4'te arayüzdeki ilerleme çubuğu buradan beslenecek.
4. PDF dosyası saklanır, satır "ready" (hazır) olur.
5. **3. ya da 4. adımda bir hata olursa** (Ollama kapandı, disk doldu…) o ana kadar yazılan her şey geri silinir:

```python
try:
    self._embed_and_store(...)
    self.files.save(...)
    self.documents.update(..., status="ready")
except BaseException:
    self._remove_everything(document_id)   # vektör + dosya + satır
    raise                                   # hatayı yukarıya yine bildir
```

Bu yapı **geri alma (rollback)** olarak adlandırılır. Böylece kütüphanede "yarım doküman" kalmaz.
`index_version` da kaydediliyor: parçalama, embedding modeli ve temizlik ayarlarının kısa bir özeti. Bu ayarlardan biri sonradan değişirse eski vektörler yeni sorgularla uyumsuz olur. Uygulama bunu özet farkından anlayacak ve yeniden indekslemeyi önerecek (Faz 2). v1'de bu durumda kütüphaneyi elle silmek gerekiyordu.

## 7. Testler: `backend/tests/`
71 test var; `scripts\check.ps1` hepsini birkaç saniyede çalıştırıyor. Önemli olanlar:
- **Gerçek `data/` klasörüne dokunulmuyor:** `conftest.py` her testte geçici bir klasör veriyor. v1'de testler gerçek kütüphaneyi silebiliyordu.
- **Sahte embedder (`FakeEmbedder`):** Ollama'ya gerek kalmadan, hızlı ve tekrarlanabilir test. "3. pakette Ollama koptu" gibi bir hata isteyerek yaratılıyor ve geri almanın çalıştığı kanıtlanıyor.
- **Uç durumlar:** bozuk → `PDF_UNREADABLE`, şifreli → `PDF_ENCRYPTED`, taranmış → `PDF_NO_TEXT`, Ollama kapalı → `OLLAMA_UNAVAILABLE`. Aynı gönderide bozuk dosya olsa da diğer PDF'ler yükleniyor; v1'de bozuk dosya diğerlerini durduruyordu.
- **`@pytest.mark.ollama` testleri:** Gerçek Ollama ister, varsayılan koşuda atlanır. Elle çalıştırmak için:
  `backend\.venv\Scripts\python -m pytest -m ollama -s` (komut `backend` klasöründen çalıştırılır).

**Ölçüm (PLAN Q9):** 112 sayfalık PDF (672 parça) 3 koşuda medyan **14,4 sn**'de işlendi. v1'de 19,9 sn sürüyordu; kabul sınırı 25 sn.

## Jüri sorarsa
- *"Bir yükleme yarıda kalırsa ne olur?"* → Yazılan her şey geri alınır, kütüphane tutarlı kalır. Uygulama yükleme ortasında kapanırsa, bir sonraki açılışta yarım kalan kayıtlar temizlenir (`recover_incomplete`). İkisi de testle kanıtlandı.
- *"Neden LangChain'i (neredeyse tamamen) çıkardınız?"* → Yalnızca parçalayıcı paketi (`langchain-text-splitters`) kaldı; v1 ile birebir aynı parçalar için. Chroma ve Ollama'yı doğrudan kullanmak bağımlılık sayısını düşürdü ve davranışı açık hâle getirdi (mesafe türü, paketleme, telemetri). Vektörlerin v1 ile birebir aynı olduğu ölçüldü, yani arama kalitesi değişmedi.
- *"Kod kalitesini nasıl sağladınız?"* → Her adımdan sonra lint (ruff), tip kontrolü (mypy, strict) ve testler (pytest) çalıştı; üçü de geçmeden adım "bitti" sayılmadı.
