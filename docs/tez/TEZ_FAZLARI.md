# Tez planı: projenin tezde anlatılacak hâli

Tez yazılırken **tek çerçeve bu dosyadır.** Projenin son hâlini, birbirinin üzerine kurulan 7 aşama olarak anlatır. Sayılar 25 Aralık 2026'da kaynak dosyalarla karşılaştırıldı.

`docs/PLAN.md` ve `docs/ILERLEME.md` çalışma kaydıdır: içlerinde geri alınmış kararlar ve eski sayılar da durur. Tez onlardan yazılmaz.

## 1. Yazım kuralları

1. **Yalnız son hâl anlatılır.** Bir şey bu dosyada yoksa teze girmez. Gerekli görünüyorsa önce buraya eklenir.
2. **Sıra konuya göredir, tarihe göre değil.** Her aşama bir öncekinin çıktısını kullanır. "Baştan beri böyle planlandı" denmez; "bu seçenekler karşılaştırıldı, ölçüm sonucunda bu seçildi" denir.
3. **Denenip seçilmeyen yöntem yalnız §4'teki tabloda geçer.** "Önce yaptık, sonra vazgeçtik" diye anlatılmaz, karşılaştırma olarak verilir.
4. **Sayılar yalnız bu dosyadan alınır.** Kötüleşen sonuçlar ve sınırlılıklar da yazılır (§5, §6).
5. **Başlangıç noktasının adı "temel yapılandırma"dır:** 500/50 karakterlik parça, yalnız anlamsal arama, 4 parça, kısa istem. Önce/sonra karşılaştırmaları bununla yapılır.
6. **Mevzuat testinin 115 cevabını yazar puanladı** (§5). Bu cümle yalnız mevzuat testinin son koşusu içindir; 63 soruluk setin puanlarını 8B modeli verdi. Eski belgelerdeki "elle puan" ve "κ 0,73" sözleri teze alınmaz.
7. Faz numaraları (F14.2), karar numaraları (K-45), sürüm adları, commit ve çalışma kuralları teze girmez.

### Teze girmeyecekler

- Eski Streamlit arayüzü, "v1/v2" ayrımı, eski verinin taşınması, v1 ile karşılaştırma tabloları
- Renk, logo, arka plan ve düğme adı değişiklikleri; arayüzün ara hâlleri
- Geri alınan kararlar, düzeltilen hataların günlüğü, klasör temizliği
- Yapılmayan aday işler (yalnız "gelecek çalışma" olarak, §6)

## 2. Aşamalar

```
1 Mimari ─► 2 Doküman işleme ─► 3 Arama ─► 4 Cevap üretimi ─► 5 Analiz ve tablolar ─► 6 Arayüz ─► 7 Değerlendirme
  zemin       metin ve parça      doğru parça   kaynaklı cevap     bütün belge, hesap      kullanım      kanıt
```

### Aşama 1: Gereksinimler ve sistem mimarisi

**Amaç:** Türkçe dokümanlara, internete çıkmadan ve her cevabın kaynağını göstererek cevap veren bir sistemin zeminini kurmak.

- **Gereksinimler:** yerel çalışma (gizlilik, ücretsiz), kaynak gösterme, bilgi belgede yoksa "yok" deme, 6 GB ekran kartına sığma.
- **Yapı:** React arayüzü → FastAPI → iş akışları → RAG çekirdeği, model katmanı ve depolama. Bağımlılık yalnız içe doğrudur.
- **Veri:** sohbet ve doküman kayıtları SQLite'ta, vektörler Chroma'da.
- **İletişim:** REST ve cevabın kelime kelime akması için SSE.
- **Çalıştırma:** tek süreç, tek port; derlenmiş arayüzü de FastAPI sunar.
- **Donanım:** RTX 4050 Laptop (6 GB VRAM), Windows 11.

**Sonraki aşamaya verdiği:** çalışan sunucu, depolama ve ayar altyapısı.
**Kaynak:** `docs/ARCHITECTURE.md`, `backend/app/`

### Aşama 2: Doküman işleme

**Amaç:** Her dosyayı aynı biçime, sayfalı metin ve önizleme PDF'ine çevirmek. Böylece kaynak gösterme her biçimde aynı çalışır.

- **Biçimler:** PDF, taranmış PDF, görüntü, Word, PowerPoint, Excel, CSV, metin, Markdown, HTML. Eski Office biçimleri LibreOffice kuruluysa çevrilir.
- **OCR:** yalnız metni olmayan ya da bozuk sayfada çalışır (Tesseract, Türkçe + İngilizce).
- **Tablolar:** her satır sütun adlarıyla yazılır ("Ay: Ocak · Tutar: 1000").
- **Parçalama:** madde ve başlık sınırından, en çok 1200 karakter, 100 örtüşme. Her parça kendi madde adını taşır.
- **Yükleme:** arka planda sırayla işlenir, ilerleme gösterilir. Aynı dosya ikinci kez işlenmez, tekrar eden parça bir kez vektöre çevrilir.

**Sonraki aşamaya verdiği:** sayfası ve maddesi belli metin parçaları.
**Kaynak:** `backend/app/rag/ingestion/`, `docs/walkthrough/faz10.md`

### Aşama 3: Arama

**Amaç:** Soruyu cevaplayan parçayı bulmak. Cevabın doğruluğu önce buna bağlıdır.

1. **Soruyu hazırlama:** günlük sözlere resmî karşılığı eklenir ("vize" → "ara sınav"); sohbetteki önceki sözler aramaya katılır.
2. **Geniş arama:** anlamsal arama (`embeddinggemma`) ve kelime araması (BM25) 40'ar parça getirir; sıralar RRF ile birleşir, 50 aday kalır.
3. **Yeniden sıralama:** `bge-reranker-v2-m3` soruyu ve adayı birlikte okuyup puanlar.
4. **Belge düzeltmesi:** soruda geçmeyen bir fakültenin özel yönergesi geriye düşer; başka bir belgenin yürürlükten kaldırdığı belgede aranmaz.

**Sonuç (63 soruluk set):** Recall@1 0,70 → **0,95** · Recall@4 0,95 → **0,98** · MRR 0,818 → **0,965** · devam soruları 9/10 → **10/10**.

**Sonraki aşamaya verdiği:** sıralı, kaynağı belli parçalar.
**Kaynak:** `backend/app/rag/retrieval/`, `backend/app/rag/query/`, `eval/results/F14_sonuc.md`

### Aşama 4: Cevap üretimi ve doğrulama

**Amaç:** Bulunan parçalardan kısa, kaynaklı ve denetlenmiş cevap üretmek.

- **Varsayılan model:** Ministral 8B, `IQ4_XS` nicemlemeyle (4,7 GB) bütünüyle ekran kartında, llama.cpp sunucusunda; 33–38 token/sn.
- **Üç bölümlü cevap:** model önce hükmü alıntılar (HÜKÜM), sonra şartları karşılaştırır (DEĞERLENDİRME), en son sonucu yazar (CEVAP). Sıra, çıktı dilbilgisiyle (GBNF) zorunlu tutulur. Ekrana yalnız CEVAP akar.
- **Kodla denetim:** alıntı kaynakta var mı, kaynak numarası doğru mu, hesap doğru mu? Uydurma alıntı ya da yanlış hesapta cevap bir kez yeniden yazdırılır.
- **Güvenlik:** kendini yineleyen üretim durdurulur; sistem talimatını isteme girişimi modele gitmez; resmî belge isteğinde model ayrıca uyarılır.
- **Karşılaştırma modelleri:** her model kendi en iyi ayarıyla çalışır.

| Model | Rolü | Puan (114 üzerinden) | "Belgede yok" soruları |
|---|---|---|---|
| Ministral 8B | varsayılan | **111** | 6/6 |
| Ministral 3B | hızlı seçenek (4 parça, kısa istem) | 101 | 6/6 |
| BİLGE 9B Base | Türkçe odaklı karşılaştırma modeli, deneysel | 71 | 5/6 |

BİLGE için yazılacaklar: Base model olduğu için sohbet şablonu yoktur, örnekli tamamlama metniyle çalışır; topluluğun hazırladığı resmî olmayan GGUF sürümü kullanıldı; TÜBİTAK onayı ima edilmez. BibTeX kaydı: `docs/spikes/bilge.md`.

**Sonraki aşamaya verdiği:** kaynak numaralı cevap ve dayanağı.
**Kaynak:** `backend/app/rag/generation/`, `backend/app/rag/prompting/`, `backend/app/llm/`, `docs/walkthrough/faz14.md`

### Aşama 5: Doküman analizi ve tablo soruları

**Amaç:** Birkaç parçayla cevaplanamayan iki soru türünü çözmek: "bu belge ne anlatıyor?" ve "kaç tane, ortalama kaç?"

- **Doküman analizi:** belge bölüm bölüm okunur, notlar birleştirilir, sayfa atıflı rapor yazılır (Özet, Ana konular, Önemli bilgiler, Değerlendirme). 30 sayfaya kadar olan belgede kendiliğinden hazırlanır. 112 sayfa: 122 sn (3B).
- **Yorumlu mod:** kaynaklı cevabın altına, ayrı başlıkta modelin değerlendirmesi eklenir.
- **Tablo soruları:** satırlar SQLite'a yazılır. Model yalnız işlemi, sütunu ve koşulu seçer; sorguyu kod kurar, sonucu veritabanı hesaplar. Kullanılan koşul cevabın altında görünür.
- **Tablo ölçümü:** 41.570 satırlık gerçek dosyada, daha önce görülmemiş 15 sorunun **13'ü** doğru. Düzeltmelerden sonraki 63/65 yalnız "düzeltme sonrası" notuyla verilir.

**Sonraki aşamaya verdiği:** rapor ve hesaplanmış cevap.
**Kaynak:** `backend/app/services/analysis.py`, `backend/app/rag/tables/`, `docs/walkthrough/faz16.md`

### Aşama 6: Kullanıcı arayüzü

**Amaç:** Cevabı kolay okutmak ve kaynağını tek tıkla denetletmek. Yalnız bugünkü ekranlar anlatılır.

- **Sohbet:** akan cevap, durdurma, `[1]` atıfları, sağda açılan kaynak paneli (alıntı ve PDF'in o sayfası), doküman seçimi, model seçimi.
- **Dokümanlar:** yükleme, önizleme, analiz raporu, sayfa metni, parçalar.
- **Laboratuvar:** arama yöntemlerinin karşılaştırması, modele giden istem, ölçüm panosu.
- **Erişilebilirlik:** klavyeyle kullanım, ekran okuyucu bildirimleri, hareket azaltma; ölçülen en düşük yazı kontrastı 4,53:1.
- **Teknoloji:** React 19, TypeScript, Tailwind v4, hazır cam bileşen kütüphanesi (liquid-glass, MIT).

**Sonraki aşamaya verdiği:** kullanıcının gördüğü bütün sistem.
**Kaynak:** `frontend/src/`, `docs/ARCHITECTURE.md` "Arayüz", `docs/accessibility-faz8.md`. Ekran görüntüleri tez yazılırken yeni alınır. Laboratuvar için **Arama denemesi** ve **İstem** sekmeleri kullanılır; **Ölçümler** sekmesindeki deney grafiği ve ham tablo iç kayıt adları taşır, teze konmaz.

### Aşama 7: Test ve değerlendirme

**Amaç:** Sistemin ne kadar doğru çalıştığını göstermek. Ölçüm betikleri uygulamanın kendi kodunu çalıştırır.

| Set | İçerik | Ne ölçer |
|---|---|---|
| 63 soru | 2 PDF; 57 cevaplı, 6 "belgede yok" | arama ve cevap kalitesi |
| Çok biçimli, 35 soru | Word, PowerPoint, Excel, taranmış PDF | biçimlerin etkisi |
| Üniversite mevzuatı, 116 senaryo | 53 gerçek belge; danışmanın soruları | gerçek kullanım |
| Tablo, 65 soru | 41.570 satırlık Excel | hesap soruları |

- **Cevap puanı:** 0/1/2; Ministral 8B hakem olarak verir. "Belgede yok" cevapları kuralla puanlanır.
- **Mevzuat puanı:** 0–100. 80 ve üstü Başarılı, 40–79 Kısmen, 40'ın altı Başarısız.
- **Saklı sorular:** mevzuat setinin 34 sorusu iyileştirme sırasında ayrı tutuldu. Biri (P29) yanlışlıkla okunduğu için puandan çıkarıldı, 33 kaldı.
- **Yazılım testleri (25 Aralık):** 525 backend ve 75 arayüz testi geçti; `app/rag` ve `app/services` kapsamı %94.

**Kaynak:** `eval/`, `eval/results/F18_sonuc.md`, `eval/results/F14_sonuc.md`, `eval/README.md`

## 3. Önerilen tez bölümleri

Fakültenin tez kılavuzu farklı bir düzen istiyorsa kılavuz geçerlidir.

| Bölüm | İçerik |
|---|---|
| 1. Giriş | Problem, amaç, kapsam |
| 2. Kuramsal temel ve ilgili çalışmalar | Dil modelleri, RAG, embedding, BM25, yeniden sıralama, nicemleme (literatür taraması gerekir) |
| 3. Gereç ve yöntem | Aşama 1–5, değerlendirme yöntemi (Aşama 7) |
| 4. Uygulama | Aşama 6, ekran görüntüleri |
| 5. Bulgular | §5'teki sayılar, §4'teki karşılaştırmalar |
| 6. Tartışma ve sonuç | §6 sınırlılıklar, gelecek çalışma |

## 4. Karşılaştırılan seçenekler

"Neden bunu seçtin?" sorusunun cevabı. Satırlar farklı koşullarda ölçüldü; bir satırın sayısı başka satırla karşılaştırılmaz.

| Konu | Seçilen | Karşılaştırılan | Ölçüm |
|---|---|---|---|
| Arama | Anlamsal + BM25 + yeniden sıralama | yalnız anlamsal; sıralayıcısız birleşik arama | Sıralayıcısız birleşik arama 3B'nin puanını 90'dan 86'ya düşürdü. Mevzuatta gereken alıntıyı getirme oranı sıralayıcısız 0,71, sıralayıcıyla 0,81 |
| Embedding | `embeddinggemma` | `bge-m3`, `qwen3-embedding:0.6b` | Temel yapılandırmada Recall@4: 0,95 / 0,93 / 0,91. `qwen3` sorgu talimatıyla 0,95, ama "yok" soruları 5/6 |
| Parçalama | madde sınırından 1200/100 | sabit 500/50 | Anlamsal aramada Recall@4 1,00'a karşı 0,95. Önekler ve madde başlığı da birlikte değişti |
| 8B'nin çalışma biçimi | `IQ4_XS`, tamamı ekran kartında | Ollama'nın 6 GB'lık sürümü, yarısı işlemcide | 33–38'e karşı 7,8–15,9 token/sn |
| İstem | alıntı → değerlendirme → cevap | kısa, serbest cevap | 8B 98 → 111/114. Arama da değişti; fark yalnız istemden değil |
| Tablo sorusu | model plan seçer, kod sorgular | modele doğrudan SQL yazdırmak | SQL ile 10 sorunun 5'i doğru; planla ayrı 15 sorunun 13'ü |
| OCR verisi | `tessdata_fast` | `tessdata_best` | 4 sayfa: 3,4 sn'ye karşı 11,0 sn; metin %99,2 aynı |
| Word, PowerPoint, Excel okuma | biçimin kendi okuyucusu | PDF kütüphanesinin Office okuyucusu | Öbürü tabloları bozdu, slaytları tek sayfaya yığdı, Excel'de metin hücrelerini kaybetti |

Kaynak: `eval/results/F3_uretim.md`, `F10_kapi.md`, `F11_dogruluk.md`, `F13_6_iyilestirme.md`, `F14_sonuc.md`; `docs/PLAN.md` §11 (K-30, K-31, K-45, K-52).

## 5. Tezde kullanılacak sonuçlar

| Ölçüt | Temel yapılandırma | Son hâl |
|---|---|---|
| **Mevzuat testi, 115 soru (100 üzerinden)** | 36,4 (ön puan) | **71,1** (yazarın puanı) |
| Aynı test, iki hâl de ön puanla | 36,4 | 70,1 |
| Saklı 33 soru, ilk kez puanlandığında (ön puan) | 34,8 | **69,1** |
| Başarılı / Kısmen / Başarısız | 13 / 43 / 59 (ön puan) | **55 / 51 / 9** (yazarın puanı) |
| Kaynak numarası taşıyan cevap | 0/128 | **123/128** |
| Mevzuat cevabının süresi, ortanca | 6,4 sn | 12,6 sn |
| 8B, 63 soruluk set (114 üzerinden) | 98 | **111** |
| 3B, 63 soruluk set | 90 | **101** |
| Çok biçimli set, 8B / 3B (62 üzerinden) | 62 / 59 | 59 / 56 (geriledi) |
| 3B'de ilk kelime | 0,46 sn | 1,1 sn (geriledi) |

### Puanlar nasıl verildi?

- **Önceki koşular** (temel yapılandırma ve 17 Aralık koşusu) yapay zekâdan yardım alınarak puanlandı.
- **Son koşunun** 115 cevabını yazar puanladı (ortalama 71,1). Tezin ana sonucu budur. Hasan, puanları kendi değerlendirmesine göre verdiğini 27 Aralık 2026'da bildirdi.
- **Son koşunun ön puanı da var:** yazardan önce, yine yapay zekâ yardımıyla verildi (ortalama 70,1). İki işe yarar: temel yapılandırmayla aynı puanlamada karşılaştırma (36,4 → 70,1) ve aşağıdaki uyum ölçümü.

İki puanlamanın uyumu yalnız rastgele seçilen 24 soruda ölçülür: yazar onları ön puanları görmeden puanladı (25 Aralık'ta teyit etti).

| Ölçü, 24 soru | Sonuç |
|---|---|
| Ortalama, ön puan / yazar | 74,3 / 79,8 |
| Korelasyon (Pearson) | 0,94 |
| Ortalama fark | yazar 5,5 puan daha yüksek (%95 güven aralığı 2,3–8,4) |
| En çok 10 puan fark olan soru | 18/24 |
| Aynı sınıfa düşen soru | 16/24 (Cohen κ 0,41) |

Yorum: iki puanlama cevapları benzer sıralıyor, ön puanlama biraz daha katı. Sınıfı değişen 8 sorunun 6'sında puanlar 80 sınırının iki yanında kaldı. κ değeri düşük olduğu için tezde gizlenmez, korelasyonla birlikte verilir.

Kalan 91 soruda iki puan neredeyse aynı (en büyük fark 5, sınıf 91/91). Bu yakınlık bağımsız uyum kanıtı olarak yazılmaz; 115 soru için korelasyon verilmez.

### Referans cevapların kontrolü

Puanlanan 115 referansın hepsi kontrolden geçti: 21'ini yazar onayladı; kalan 94'ü, yapay zekâdan yardım alınarak kaynak metinle yeniden karşılaştırıldı. Bu ikinci kontrolde iki kusur bulundu ve düzeltildi: Ö17 kısmen hatalıydı, Ö23'te bir istisna eksikti. Ön puanlar bu düzeltmelerden etkilenmedi. Tezde 94 referans için "yazar doğruladı" yazılmaz.

**Bu satırlar okunurken:**

- Temel yapılandırmanın kısa süresi yanıltıcıdır: 128 cevabın 54'ü yalnız "Bu bilgi dokümanda yok." idi.
- Saklı soruların 69,1'i 17 Aralık koşusundandır. Son koşuda 69,0 çıktı, ama sorular artık görülmüş sayılır.
- 63 soruluk setin son puanları 17 Aralık'tandır; son üretim koşusundan sonra küçük güvenlik ekleri yapıldı.
- 112 sayfalık test dosyası aynı kanunun dört kopyasıdır. Uygulamada, 8B yüklüyken üç yüklemede 9,8, 9,1 ve 6,2 sn'de hazır oldu (25 Aralık); tezde "6–10 sn" yazılır.

## 6. Sınırlılıklar ve gelecek çalışma

- Mevzuat testinde yaklaşık beş cevaptan biri yanlış bilgi içeriyor. Gereken metnin tamamı modele verildiğinde de ortalama 76,0: kaybın çoğu aramadan değil, modelin metni yanlış yorumlamasından.
- Mevzuat testini projenin yazarı puanladı; proje dışından bir değerlendirici yok. Temel yapılandırmanın ve hata türlerinin değerlendirmesi ön puanlamadan geliyor. 63 soruluk sette hakem, ölçülen modellerden biridir (8B).
- Referans cevapları bir mevzuat uzmanı incelemedi. P29'un referansı kesinleşmediği için puanı yok.
- 63 soruluk set, belgeler bilinerek hazırlandı. Çok turlu soru sayısı (4) kesin sonuç için az.
- Mevzuat testi yalnız 8B ile, tablo ölçümü yalnız 8B ile yapıldı.
- OCR'ın doğruluğu taramaya bağlıdır; el yazısı okunmaz.
- Eski Office biçimleri (.doc, .ppt, .xls) LibreOffice ister; geliştirme bilgisayarında kurulu olmadığı için gerçek dosyayla denenmedi.
- İki tabloyu birleştiren sorular hesaplanamaz.

**Gelecek çalışma:** BİLGE'nin talimat verisiyle eğitilmesi, daha büyük bir modelle karşılaştırma, bağımsız değerlendiricilerle puanlama, çok kullanıcılı kullanım.

## 7. Tez yazılmadan önce kapanacaklar

| # | İş | Kim | Neden |
|---|---|---|---|
| 1 | ~~24 soruluk puan kontrolü~~ | Hasan | Bitti, sonucu §5'te |
| 2 | ~~Kontrolün sonucunu işlemek~~ | – | Bitti |
| 3 | 115 cevabı yazar puanladı; yöntem paragrafı buna göre yazıldı (aşağıda) | Hasan okuyacak | Jüri sorar; gerçekte nasıl yapıldıysa öyle yazılır |
| 4 | Tez kılavuzunu projeye eklemek (Hasan'da var): sayfa düzeni, kaynak gösterme, yapay zekâ beyanının yeri | Hasan | Bölüm düzeni buna göre kesinleşir; beyanın metni aşağıda |
| 5 | Literatür taraması | tez yazımı sırasında | Depoda yok; kaynaklar tek tek doğrulanır, uydurma kaynak yazılmaz |

### Puanlama yöntemi paragrafı (taslak)

> Sistemin son hâli, Çukurova Üniversitesi mevzuatına ilişkin 116 senaryoyla denenmiştir. Her senaryo için mevzuat belgelerine dayanan bir referans cevap hazırlanmış, cevapta bulunması ve bulunmaması gereken bilgiler belirlenmiştir. Sistemin cevapları bu referanslarla karşılaştırılarak 0–100 arasında puanlanmıştır: 80 ve üzeri başarılı, 40–79 kısmen başarılı, 40'ın altı başarısız sayılmıştır. Referansı kesinleşmeyen bir senaryo puanlamaya alınmamıştır. Referans cevapların hazırlanmasında yapay zekâ araçlarından yardım alınmıştır. Temel yapılandırmanın ve geliştirme sürecindeki koşuların cevapları yapay zekâ yardımıyla, son hâlin cevapları yazar tarafından puanlanmıştır. Son hâl için yapay zekâ yardımıyla ön puanlar da çıkarılmıştır. Rastgele seçilen 24 senaryoyu yazar bu ön puanları görmeden puanlamış, iki puanlama arasındaki korelasyon 0,94 bulunmuştur.

- Bulgular bölümünde ortalama 71,1 ile birlikte §5'teki 24 soruluk uyum tablosu verilir (ortalama fark 5,5 puan, κ 0,41).
- "Ön puanları görmeden" sözü yalnız 24 senaryo için kullanılır, 115'in hepsi için yazılmaz.

### Yapay zekâ beyanı (taslak)

> Bu çalışmada yazılımın geliştirilmesinde, referans cevapların hazırlanmasında, geliştirme sürecindeki koşuların puanlanmasında ve son koşunun ön puanlamasında yapay zekâ araçlarından yardım alınmıştır. Mevzuat testinin son koşusundaki puanları yazar vermiştir. Gereksinimlerin belirlenmesi ve çalışmanın sorumluluğu yazara aittir.

- Tezde "yapay zekâ kullanıldı" yerine "yapay zekâdan yardım alındı" yazılır.
- Yöntem bölümünde puanlamanın nasıl yapıldığı ayrıca anlatılır (yukarıdaki paragraf). Danışman ya da kılavuz daha ayrıntılı beyan isterse o esas alınır.
