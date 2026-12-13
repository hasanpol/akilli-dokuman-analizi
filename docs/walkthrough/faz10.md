# Faz 10: Her biçimi okumak ve dokümanı analiz etmek

Faz 9'da uygulama yalnız metni olan PDF'leri okuyabiliyordu. Taranmış bir PDF'te "metin yok" hatası veriyor, Word ya da PowerPoint dosyasını hiç kabul etmiyordu. Bu fazda üç şey eklendi:

1. **Her biçimi okuma:** taranmış PDF (OCR ile), Word, PowerPoint, Excel, CSV, düz metin, Markdown, HTML ve görüntüler.
2. **Yorumlu cevap:** cevap yine kaynaklı, altına ayrı bir "Değerlendirme" bölümü eklenir.
3. **Doküman analizi:** dokümanın tamamı okunur; özet, ana konular, önemli bilgiler ve değerlendirmeden oluşan, sayfa atıflı bir rapor yazılır.

## 1. Ana fikir: her dosyayı ortak bir biçime çevirmek

En önemli tasarım kararı şu (K-30): hangi dosya gelirse gelsin, önce iki şeye çevrilir:

- **sayfa metinleri:** `list[Page]`, yani "1. sayfanın metni, 2. sayfanın metni…" listesi;
- **önizleme PDF'i:** dosyanın ekranda gösterilecek PDF hâli.

Bundan sonrası, yani parçalama, embedding, arama ve atıf, Faz 1'den beri nasılsa öyle çalışır. Hiçbiri dosyanın aslında Word mü, PowerPoint mü olduğunu bilmez. Bu yüzden eski PDF yolunda hiçbir şey değişmedi. F10.4'te bunu ölçtük: 57 sorunun 57'sinde arama aynı parçaları aynı sırada getirdi.

"Sayfa 3" dediğimizde önizleme PDF'inin 3. sayfasını kastediyoruz. PowerPoint'te her slayt bir sayfa olduğu için arayüz orada "slayt" yazar (`unit_name()`).

Kod `backend/app/rag/ingestion/formats/` klasöründe. Her biçimin kendi dosyası var. Hepsi aynı şeyi döndürür: `Converted` adında bir veri sınıfı (`base.py`):

```python
@dataclass
class Converted:
    kind: str            # "pdf", "docx", "pptx"…
    pdf: bytes           # önizleme PDF'i
    pages: list[Page]    # sayfa metinleri
    ocr_pages: int       # kaç sayfa OCR ile okundu
    notes: list[str]     # kullanıcıya gösterilecek notlar
```

`__init__.py` içindeki `convert()` fonksiyonu bir santral gibidir: dosyanın uzantısına bakar (`KINDS` sözlüğü), doğru okuyucuyu çağırır. Bunu yapmadan önce dosyanın içine de bakar. Örneğin adı `.docx` olan ama aslında eski `.doc` biçiminde kaydedilmiş bir dosya, ilk 8 baytından (`_OLE` imzası) tanınır. Parolalı Office dosyaları da içlerindeki `EncryptedPackage` yazısından tanınır ve Türkçe bir hata mesajı döner.

## 2. OCR: resimdeki yazıyı okumak (`ocr.py`)

OCR (Optical Character Recognition), sayfanın resmine bakıp harfleri tanır. PyMuPDF'in içinde Tesseract zaten var; ona yalnız Türkçe ve İngilizce "dil verisi" dosyaları lazım. `scripts/setup-ocr.ps1` bu dosyaları `C:\AI\tessdata` klasörüne indirir ve SHA-256 özetleriyle doğrular. İki ders:

- Tesseract, yolunda "Ö" gibi Türkçe karakter olan klasörü açamıyor. Kullanıcı klasörünün adında "Ö" olduğu için veri `C:\AI\` altında duruyor.
- `fast` modeli `best` modelinden 3,2 kat hızlı, okuduğu metin neredeyse aynı (944 ve 946 kelime). Bu yüzden `fast` seçildi (K-31).

**Hangi sayfa OCR'lanır?** Her sayfa değil. `needs_ocr()` iki duruma bakar: sayfada neredeyse hiç harf yoksa (taranmış sayfa) ya da çıkan metin bozuksa (`garbled_ratio`: tanınmayan karakter oranı yüksekse). Metinli sayfa olduğu gibi kalır. Böylece hem metinli hem taranmış sayfası olan "karışık" bir PDF de doğru okunur.

**Yan taranmış sayfa:** `read_page()` önce sayfayı olduğu gibi okur. Kelimeler anlamlı görünmüyorsa (`word_quality`, ünlü harf ve büyük-küçük harf düzenine bakar) sayfayı 90°, 180° ve 270° döndürerek yeniden dener ve en çok "doğal kelime" çıkan yönü seçer. Döndürmeyi sayfaya değil, sayfanın resmine uyguluyoruz (`Matrix.prerotate`). Sayfayı döndürmek metnin kenarlarını kesiyordu.

## 3. Office dosyaları: HTML üzerinden PDF'e (`render.py`, `word.py`, `slides.py`, `sheets.py`)

PyMuPDF Office dosyalarını kendisi de açabiliyor, ama denediğimizde Word tabloları düz metne dönüştü, sunumun bütün slaytları tek sayfaya yığıldı, Excel'deki yazılar kayboldu. Bu yüzden her biçimi kendi kütüphanesiyle okuyoruz (python-docx, python-pptx, openpyxl). İçeriği önce basit HTML'e çevirip PyMuPDF'in `Story` aracıyla PDF sayfalarına diziyoruz.

- **Word:** paragraflar ve tablolar belgedeki sırasıyla okunur. Başlık seviyesi, liste maddeleri, metin kutuları ve sayfa sonları korunur. Birleştirilmiş tablo hücresi bir kez yazılır. Belgenin içindeki resimlerde yazı varsa OCR'lanır (`office_images.py`).
- **PowerPoint:** her slayt bir sayfa. Şekiller okuma sırasına (yukarıdan aşağı, soldan sağa) dizilir. Gruplar, tablolar, grafik verileri, resimlerdeki yazı ve konuşmacı notları da okunur.
- **Excel ve CSV:** bir tabloyu parça parça arayan sistem için en zor durum, "1000" sayısının hangi sütuna ait olduğunu kaybetmektir. Bu yüzden her satır sütun başlıklarıyla birlikte yazılır: `Ay: Ocak · Tutar: 1000`. Tarihler `13.12.2026` biçiminde, yüzdeler `%15` olarak, doğru/yanlış değerleri "Evet/Hayır" olarak yazılır. Her 40 satır bir sayfa olur; 20.000 satırdan sonrası okunmaz ve bu kullanıcıya not olarak söylenir.
- **Metin dosyaları (`text.py`):** Türkçe metin dosyaları farklı kodlamalarla kaydedilmiş olabilir. `decode_text()` sırayla BOM işaretine, UTF-16 belirtilerine, UTF-8'e ve Windows-1254'e bakar. İçinde sıfır baytları olan "metin" dosyası aslında ikili dosyadır ve reddedilir.

`render_flow()`, `Story`'nin `element_positions` özelliğini kullanır: PDF'e dizilen her bloğun hangi sayfaya düştüğü kaydedilir. Sayfa metinleri bu kayıttan kurulur. Böylece "s. 3" dediğimizde metin gerçekten önizlemenin 3. sayfasındadır.

## 4. Depolama (`file_store.py`, `models.py`, `db.py`)

Her doküman için üç dosya saklanır: `<id>.pdf` (önizleme), `<id>.original.docx` (kullanıcının yüklediği dosya, PDF değilse) ve `<id>.pages.json` (sayfa metinleri). Yeniden indekslerken dosyayı tekrar okumak (ve tekrar OCR'lamak) gerekmez; saklanan metin kullanılır.

Veritabanına yeni sütunlar eklendi (`kind`, `extension`, `ocr_pages`, `notes`). Eski veritabanında bu sütunlar yok. `_add_missing_columns()` açılışta eksik sütunları varsayılan değerleriyle ekler (`ALTER TABLE … ADD COLUMN`). Buna "şema göçü" denir: eski kullanıcının verisi bozulmadan yeni sürüme taşınır.

## 5. Yorumlu cevap modu ve bir istem dersi

Kullanıcı yazı kutusundaki düğmeyle **Kaynağa sadık** ya da **Yorumlu** modu seçer. İstek `mode` alanını taşır. `ChatService._template_key()` yorumlu modda `rag_analysis` şablonunu seçer. Varsayılan mod ve şablonu (`rag_chat@v1`) değişmedi; değiştirmek değerlendirme kapısından geçmeyi gerektirirdi (K-08).

Şablonu dört kez yazdık ve her seferinde 63 soruyla ölçtük (`eval/results/F10_kapi.md`). Küçük modellerle çalışmanın iyi bir dersi:

- **v1** "Önce kaynaklara bak. 1. şunu yaz, 2. bunu yaz" diyordu. 3B model bu talimat iskeletini cevabın içine yazdı: "Kaynaklar soruyu cevaplıyor. 1. Kaynaklardan alınan cevap: …"
- **v2** cevabın biçimini `<buraya cevap>` gibi bir yer tutucuyla gösterdi. Model yer tutucuyu da aynen kopyaladı.
- **v3** önceden ölçülmüş bir şablonun düz anlatımını aldı ve yalnız "sonra **Değerlendirme:** yazıp yorumla" cümlesini ekledi. İskelet sızıntısı bitti.
- **v4** her cümleye kaynak numarası istedi ve "konu kaynakta anılsa bile sorulan ayrıntı yazmıyorsa 'yok' de" kuralını ekledi.

Sonuç: 8B "yok" sorularının 6'sında da doğru davrandı, atıfların hepsi geçerliydi. 3B bir soruda ("Chroma hangi dilde yazılmıştır?") genel bilgisiyle "Python" dedi; aynı soruyu önceden ölçülmüş şablon da geçemiyor. Bu yüzden arayüz yorumlu modda 8B'yi öneriyor (K-34).

## 6. Doküman analizi (`services/analysis.py`)

"Bu dokümanı özetle" sorusuna normal yol cevap veremez: arama yalnız 4 parça getirir, 112 sayfalık bir kanunun özeti 4 parçadan çıkmaz. Dokümanın tamamı da tek seferde modele sığmaz, çünkü modelin bağlamı 4096 token. Çözüm **map-reduce** denen iki aşamalı yöntem:

1. **Map (parçala ve not al):** `split_sections()` sayfaları modelin bağlamına sığacak bölümlere toplar. Her bölüm `doc_notes@v1` istemiyle modele verilir; model her maddesinin sonunda `(s. N)` olan kısa notlar yazar. `clean_notes()` yalnız madde satırlarını tutar.
2. **Reduce (birleştir):** Notların toplamı hâlâ sığmıyorsa `_condense()` notları gruplar hâlinde yeniden kısaltır. Sonra `doc_report@v1` istemiyle rapor yazılır: `## Özet`, `## Ana konular`, `## Önemli bilgiler`, `## Değerlendirme`.

Kısa dokümanda 1. aşama atlanır; metnin kendisi doğrudan rapora gider.

`analyze()` bir **üreteçtir** (generator): `yield` ile adım adım olay verir. `AnalysisStatus("Sayfa 40–42 okunuyor (15 / 40)", 0.32)` ilerleme çubuğunu, `AnalysisToken` ekrana akan kelimeleri taşır. Bitince `AnalysisDone`, hata olursa `AnalysisError` gelir. Sohbet servisindeki akışla aynı fikir.

Uzun bir dokümanın analizi dakikalar sürer (112 sayfa, 3B: 291 saniye). Bu yüzden rapor `document_analyses` tablosuna kaydedilir. Aynı doküman ve model için ikinci istek modeli hiç çalıştırmaz, rapor 4 milisaniyede gelir. Doküman silinince rapor da silinir: tablo, dokümanlar tablosuna `ON DELETE CASCADE` yabancı anahtarıyla bağlı.

İlk ölçümde rapor 1100 token sınırına takıldı ve "Değerlendirme" bölümü eksik kaldı. Sınır 1600'e çıkarıldı. Ayrıca model sınıra takılırsa (`stop_reason == "length"`) raporun sonuna görünür bir not eklenir; kullanıcı kesilmiş bir raporu tam sanmamalı.

**Sohbette özet:** `rag/query/intent.py` içindeki `is_summary_request()` sorunun özet isteği olup olmadığına bakar ("özetle", "bu doküman ne anlatıyor", "raporu değerlendir"…). Kural bilerek dar tutuldu. Test dosyası, değerlendirme setlerindeki hiçbir gerçek sorunun yanlışlıkla yakalanmadığını denetliyor; "Bu risk değerlendirmesi kim yapar?" özet isteği değildir. Soru özet isteğiyse ve kapsamda en çok 3 doküman varsa `ChatService._summarize()` arama yapmadan analiz raporunu cevap olarak akıtır.

## 7. API

- `GET /api/documents/formats`: desteklenen uzantılar, OCR kurulu mu, LibreOffice var mı.
- `GET /api/documents/{id}/original`: yüklenen asıl dosya.
- `GET /api/documents/{id}/analysis`: saklı rapor (yoksa `null`).
- `POST /api/documents/{id}/analysis`: yeni rapor, SSE akışıyla. `{"force": true}` saklı raporu yeniden üretir.

## 8. Arayüz

- `lib/formats.ts`: dosya seçme penceresinin süzgeci (`ACCEPT`), biçim adı ve simgesi (`kindInfo`), "12 sayfa · 3 sayfa OCR" yazısı (`sizeText`).
- `features/documents/AnalysisPanel.tsx`: Analiz sekmesi. `streamAnalysis()` akışını okur, ilerleme çubuğunu ve akan raporu gösterir. Rapordaki `(s. 12)` yazıları düğmeye çevrilir; tıklanınca önizleme o sayfaya gider. `pageLinks()` Markdown'ın ürettiği kalın ve italik öğelerin de içine girer (fonksiyon kendini çağırır: özyineleme), çünkü model atıfları bazen `*(s. 45)*` diye italik yazıyor.
- `Composer.tsx` içindeki `ModeToggle`: cevap modu düğmesi. Seçim Zustand tercihlerinde (`preferences.ts`) saklanır; sayfa yenilense de kalır. Doküman seçili değilken kapalıdır.
- `MessageView.tsx`: doküman analizi cevabında `(s. N)` atıfları o dokümanın sayfasına bağlanır.
- Dokümanlar sayfası OCR kurulu değilse kurulum komutunu gösteren bir uyarı verir.

## Ölçümler

| | Sonuç |
|---|---|
| Arama (çok biçimli okumadan sonra) | 57/57 soru aynı sırayla, R@4 0,95 |
| 112 sayfa işleme | 13,5 sn |
| 4 sayfalık tarama OCR | 3,4 sn |
| Yorumlu mod, 8B | "yok" 6/6, atıf %100 |
| Yorumlu mod, 3B | "yok" 5/6, atıf %98,8 |
| 112 sayfa analiz, 3B | 291 sn; sonra önbellekten 4 ms |
| Testler | 335 Python + 36 arayüz, `check.ps1` 8/8 |
