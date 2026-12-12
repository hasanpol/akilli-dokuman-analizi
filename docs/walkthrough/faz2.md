# Faz 2 anlatımı: Arama ve değerlendirme (önce ölç)

Bu fazın kuralı şuydu: **önce ölç, sonra değiştir.** İlk iş, v1'in arama sonuçlarını v2 koduyla aynen yeniden üretmekti. Ardından her deneyde tek bir şey değiştirildi ve yalnız ölçümde gerçekten kazandıran değişiklik varsayılan yapıldı. Sonuç: arama v1'den biraz daha iyi, devam sorularında belirgin şekilde daha iyi, ve her iddianın arkasında bir ölçüm var.

## 1. Ölçüm verisi: `eval/datasets/`
v1'in test setleri ve PDF'leri buraya **kopyalandı**; asılları `Veri/`'de duruyor, çünkü v1 uygulaması F9'a kadar çalışmaya devam ediyor.
- `test_seti_63.csv`: 63 soru. Her sorunun yanında **kanıt** var, yani cevabı içeren cümle. "Dokümanda yok" soruları dışında 57 soru ölçülüyor.
- `devam_seti.csv`: "Peki bunun cezası ne?" gibi sohbet zincirleri. Bu fazda her soruya kanıt cümlesi eklendi; kanıtların PDF'te birebir geçtiği bir betikle doğrulandı. Böylece devam soruları da otomatik ölçülebiliyor.

## 2. Ölçütler: `eval/metrics.py`
- **Kanıt sırası:** Arama 8 parça getirir. Kanıt cümlesi kaçıncı parçanın içinde geçiyor? Boşluk ve satır sonu farkları önemsenmez; parça doğru dokümandan gelmelidir.
- **Recall@4:** Kanıtı ilk 4 parçada gelen soruların oranı. Modele 4 parça gidiyor; kanıt bunların içinde değilse model doğru cevabı bulamaz. Uygulamanın en önemli arama ölçütü bu.
- **MRR (v2'de eklendi):** Kanıt 1. sıradaysa 1, 2. sıradaysa 1/2, 4. sıradaysa 1/4 puan alınır ve ortalaması hesaplanır. Kanıtın "geldi mi"sine değil, "ne kadar yukarıda geldi"sine bakar.

Bu fonksiyonlar saf (dışarıya dokunmayan) olduğu için kendi birim testleri var.

## 3. Arama katmanı: `app/rag/retrieval/`
v1'de arama tek satırdı: `vektor_db.similarity_search(soru, k=4)`. Şimdi her yöntem aynı arayüzü (`Retriever`) uyguluyor: `retrieve(soru, k, dokuman_idleri)`. Böylece uygulama ve ölçüm betiği hangi yöntemin seçildiğini bilmek zorunda kalmıyor; yöntemi `build_retriever(ayarlar, ...)` kuruyor.
- **`dense.py` (yoğun arama):** Sorunun vektörüne en yakın parçalar, v1'in yöntemi. Bir de ölçüm yapıldı: embeddinggemma'nın vektörleri birim uzunlukta, yani Chroma'nın verdiği mesafe kesin olarak **kosinüs benzerliğine** çevrilebiliyor (`1 − d/2`). Arayüzde "0,64" gibi anlaşılır bir skor gösterilecek.
- **`lexical.py` (BM25):** Kelimenin kendisini arayan klasik arama motoru formülü. Ek paket kullanılmadı, formül 20 satır. İki Türkçe ayarı var:
  - **Küçük harf:** Python'da `"İ".lower()` sonucu `"i̇"` olur, Türkçede doğrusu `"i"`. `turkish_lower` bunu düzeltiyor.
  - **Kök kırpma:** "hizmetlerine" ile "hizmetleri" aynı kelime sayılmalı. Her kelimenin ilk 5 harfini almak ("hizme") basit ama bilinen bir yöntem.
- **`hybrid.py` (RRF):** Yoğun ve BM25 sonuçlarını birleştirir. Skorların ölçeği farklı olduğu için skorlar değil **sıralar** birleştirilir: her parça `1 / (60 + sıra)` puan alır, iki listedeki puanları toplanır.
- **`mmr.py`:** Birbirinin tekrarı olan parçaları aşağı iten bir yöntem. Denendi, bu sette kazandırmadı.

## 4. Ölçüm betiği: `eval/runners/retrieval.py`
```
backend\.venv\Scripts\python -m eval.runners.retrieval --label deneme_adi [--chunker structure] [--retriever hybrid] ...
```
Betik kütüphaneyi geçici bir klasörde, **uygulamanın kendi yükleme servisiyle** kurar. v1'de ölçüm kodu ile uygulama kodu ayrı yollardaydı; artık ölçülen şey kullanıcının kullandığı hattın kendisi. Her koşu `eval/results/experiments.csv`'ye bir satır yazar: ayarlar, git commit'i, sonuçlar. "Bu sayı hangi kodla ölçüldü?" sorusunun cevabı her zaman orada.

## 5. Eşdeğerlik kapısı (F2.4)
v1 ayarlarıyla v2: Recall@1/2/4/6/8 = **0,72 / 0,91 / 0,95 / 0,96 / 0,98**, v1 ile tamamen aynı. Daha önemlisi, 63 sorunun her birinde arama metni ve kanıt sırası v1 ile **birebir** aynı (63/63). Yani yeniden yazım hiçbir şeyi bozmadı. Bu sonuç bir testle (`test_v1_parity.py`) sabitlendi; ileride biri aramayı yanlışlıkla değiştirirse test kırmızı olur.

## 6. Deneyler (F2.5): neyi denedik, ne kazandı?
Ayrıntılı tablo `eval/results/F2_deneyler.md`'de. Özetle:

| Deney | Sonuç |
|---|---|
| embeddinggemma görev önekleri | Recall@1 0,72 → 0,67. Kötüleşti |
| Cümle/fıkra farkındalıklı parçalama | En iyi parça daha iyi (R@1 0,79'a kadar), ama kanıtı ikiye böldüğü sorular kayboldu. Faz 3'te üretimle ölçülecek (backlog) |
| Metin temizliği | Kötüleşti |
| BM25 tek başına | Zayıf (R@4 0,82) |
| **Hibrit (yoğun + BM25, kök 5)** | **R@4 0,95 → 0,96, R@8 0,98 → 1,00, MRR 0,830 → 0,835; R@1 ve R@2 aynı** |
| MMR | Kötüleşti |
| Skor eşiği | Güvenli eşik yok: "dokümanda yok" sorularının skorları, cevabı olan soruların skorlarıyla iç içe |

**Kazananı seçerken dikkat edilen nokta:** 57 soruda tek soru 0,0175 eder. Bir ayarı tek noktada en iyi sonucu verdiği için seçmek, test setine "ezber" (aşırı uyum) olabilir. Bu yüzden hibrit aramanın aday sayısı 8, 10, 12, 15 ve 20 ile de denendi. Hepsinde sonuç tabanla eşit ya da daha iyi çıktı, yani seçilen ayar dayanıklı.

## 7. Uygulamaya geçiş ve `reindex` (F2.6)
Kazanan ayar varsayılan oldu (`retriever=hybrid`). Arama yöntemi, saklanan vektörleri değiştirmiyor; bu yüzden yeniden indeksleme gerekmedi.
Ama parçalama ya da embedding ayarı değişirse eski vektörler geçersiz kalır. Bunun için komut eklendi:
```
backend\.venv\Scripts\python -m app.cli status     # kütüphane güncel mi?
backend\.venv\Scripts\python -m app.cli reindex    # eskimiş dokümanları yeniden işle
```
Her dokümanın hangi ayarlarla indekslendiği (`index_version`) kayıtlı. `reindex` yalnız eskimiş olanları, saklanan PDF'ten yeniden işliyor. Ollama yarıda kapanırsa komut yeniden çalıştırılınca kaldığı yerden devam ediyor. v1'de bu durumda kütüphaneyi elle silmek gerekiyordu.

## 8. Devam soruları (F2.7)
v1'in yöntemi korunuyor: soruda "bu, bunun, peki, neden…" gibi bir bağlantı kelimesi varsa son 2 soru aramaya ekleniyor. İki genişletme denendi:
- **Ek kelimeler** ("ya", "hani", "onunla"…): fark yaratmadı.
- **"3 kelimeden kısa soru devamdır" kuralı:** zarar verdi. Konu değiştiren "Embedding nedir?" sorusunu da önceki İSG sorusuyla birleştirdi ve doğru parçayı kaybettirdi. Reddedildi.

Arama düzeyinde sonuç: v1 kuralı + yoğun arama 9/10, **v1 kuralı + hibrit arama 10/10**. Kontrol soruları (konu değişimi, "dokümanda yok") hiç birleştirilmedi.

## Jüri sorarsa
- *"Aramayı nasıl iyileştirdiniz?"* → Önce v1'i birebir yeniden ürettik (63/63 soru aynı). Sonra 24 deneyi tek değişiklik ilkesiyle ölçtük. Yalnız ölçümde kazandıran hibrit arama (anlamsal + kelime araması, RRF ile birleştirme) seçildi. Recall@4 0,96, Recall@8 1,00 oldu; devam sorularında 10/10.
- *"Neden embeddinggemma'nın önerdiği önekleri kullanmadınız?"* → Denedik, bu Türkçe sette sonucu kötüleştirdi (R@1 0,72 → 0,67). Kararı belgeye değil, ölçüme göre verdik.
- *"Test setine ezber yapmadınız mı?"* → Seçilen ayarın komşu değerlerini de ölçtük; sonuç hepsinde aynı kaldı. Sınırlılık da şu: test setini dokümanları bilen ekip yazdı. Hocanın dokümanları gelince yeni bir setle tekrar ölçülecek (PLAN §10 B9).
- *"Hâlâ bulunamayan soru var mı?"* → İki tane. 2. soruda kanıt "c) Ev hizmetleri." gibi tek satırlık bir liste maddesi; 57. soruda iki kanıttan biri 7. sırada geliyor. İkisi de raporda açıklandı.
