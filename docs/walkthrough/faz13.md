# Faz 13: Hocanın 116 sorusu

Danışman hoca, üniversitenin gerçek mevzuatı üzerine 116 senaryo verdi. Bu fazın işi uygulamaya yeni özellik eklemek değil, **uygulamanın ne kadar doğru çalıştığını dürüstçe ölçmek** ve ölçümün gösterdiği sorunları gidermekti.

Son sayılar: [`eval/results/F14_sonuc.md`](../../eval/results/F14_sonuc.md).

## 1. Belgeleri toplamak (F13.1–F13.2)

`eval/runners/mevzuat.py` iki iş yapar:

- `download`: 53 PDF'i üniversitenin sitesinden indirir ve her dosyanın **SHA-256 özetini** yazar. Özet, dosyanın parmak izidir: bir harf bile değişse özet değişir. Böylece "ölçüm hangi belgelerle yapıldı?" sorusunun kesin bir cevabı olur.
- `check`: Her PDF'in okunabildiğini denetler (sayfa sayısı, taranmış sayfa var mı, Türkçe harfler bozuk mu).

## 2. Soruları uygulamanın kendisine sormak (F13.3)

`eval/runners/senaryo.py` soruları ayrı bir deneme koduna değil, kullanıcının kullandığı `ChatService`'e sorar. Ayrı kod yazılsaydı ölçülen şey uygulama olmazdı.

Her cevap, gelir gelmez bir satır olarak `.jsonl` dosyasına yazılır. 116 soru yarım saat sürer; elektrik kesilirse koşu kaldığı yerden devam eder:

```python
done = read_records(path)          # daha önce cevaplananlar
for scenario in scenarios:
    if scenario.id in done:
        continue                   # yeniden sorma
```

Hocanın tablosu yalnız **okunur**. Cevaplar kopyasına yazılır; asıl dosya hiç değişmez.

## 3. Doğru cevabı önce biz yazdık (F13.4)

Tabloda doğru cevaplar yoktu. Modelin cevabına bakıp "bu doğru görünüyor" demek yanıltıcıdır: akıcı yazılmış yanlış cevap da doğru görünür. Bu yüzden her sorunun referans cevabı **modelin cevabına bakılmadan**, yalnız belgelerden yazıldı.

`eval/runners/referans.py check` her alıntıyı söylenen sayfada arar. Alıntı orada yoksa hata verir. Bu denetim sözün belgede *geçtiğini* kanıtlar, yorumun doğru olduğunu kanıtlamaz. Yoruma açık 22 soruya bu yüzden Hasan tek tek baktı.

## 4. Saklı sorular neden var? (F13.5)

Öğrenciye sınavdan önce soruları verirseniz aldığı not bilgisini ölçmez. Yazılımda da aynısı olur: 116 soruya bakarak istemi düzeltirseniz, o 116 soruda puan yükselir, ama başka sorularda yükselmeyebilir. Buna **aşırı uyum** (overfitting) denir.

Çözüm, soruların 34'ünü baştan ayırmak oldu (`sakli.csv`). İyileştirme boyunca bu soruların cevapları okunmadı ve puanlanmadı. Gerçek başarıyı onlar gösterir.

Puanlama 0–100 arasıdır; ölçütler [`eval/README.md`](../../eval/README.md)'de yazılı. Puanı betik vermez, cevap referansla karşılaştırılarak okunur.

## 5. İlk sonuç ve ilk iyileştirme (F13.5–F13.6)

İlk ölçüm 100 üzerinden 37 çıktı. Kayıp puanın yarısı tek bir hatadandı: cevap belgede dururken "Bu bilgi dokümanda yok" demek. Nedenleri:

| Neden | Çözüm |
|---|---|
| 500 karakterlik parçalar maddeyi ortadan bölüyordu | `ArticleChunker`: madde sınırından böler, her parça kendi madde adını taşır |
| Yürürlükten kalkmış belge de aranıyordu | `retrieval/superseded.py`: başka bir belgenin "kaldırılmıştır" dediği belge aranmaz |
| Modele yalnız 4 parça gidiyordu | Daha çok parça |

Puan 67'ye çıktı, ama cevap süresi yarım dakikaya uzadı. Devamı [Faz 14](faz14.md)'te.

## Kendin dene

1. `eval/datasets/mevzuat/manifest.csv` dosyasını aç. `sha256` sütunundaki bir değeri PowerShell'de `Get-FileHash <dosya>` çıktısıyla karşılaştır.
2. Uygulamaya belgede *olmayan* bir şey sor. "Yok" demesi doğru mu? Sonra aynı konuyu belgedeki sözcüklerle sor.
3. `backend/tests/unit/test_eval_mevzuat.py` içinde asıl Excel dosyasının değişmediğini sınayan testi bul.
