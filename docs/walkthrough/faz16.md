# Faz 16: Büyük tablolar (Excel ve CSV)

Güneş paneli dosyası (41.570 satır, 20 sütun) yüklenemiyordu. Yüklenseydi de "kaç hatalı modül var?" sorusunun cevabı yanlış olurdu. Bu fazda ikisi de çözüldü.

## 1. Dosya neden yüklenmiyordu? (F16.1)

Uygulama dosyayı parçalara böler, her parçayı bir vektöre çevirir ve Chroma'ya yazar. Chroma bir seferde en çok 5461 kayıt kabul eder; bu dosyadan 6488 parça çıkıyordu. Çözüm `storage/vector_store.py` içinde bir döngü:

```python
for first in range(0, len(chunks), size):
    batch = chunks[first : first + size]
```

`range(0, 6488, 5461)` iki değer üretir: 0 ve 5461. Yani önce ilk 5461 parça, sonra kalanlar yazılır.

## 2. Arama neden sayı sayamaz?

Arama, soruya en çok benzeyen birkaç parçayı bulup modele verir. Modelin önüne en çok 27 satır kadar veri sığar. "Kaç tane?" sorusu ise 41.570 satırın hepsini ister. Sayma işini iyi yapan araç veritabanıdır.

## 3. Yeni yol

```
Excel satırları ─► SQLite dosyası (<kimlik>.tables.db)      yüklerken, bir kez

soru ─► model bir PLAN seçer ─► kod SQL'i kurar ─► SQLite hesaplar ─► Türkçe cevap
```

"T2 tabberında kaç soğuk lehim hatası var?" sorusunda modelin yazdığı plan:

```json
{"tablo": "Genişletilmiş Veri", "islem": "say",
 "filtreler": [{"sutun": "Tabber", "kosul": "eşit", "deger": ["T2"]},
               {"sutun": "Hata Kodu", "kosul": "eşit", "deger": ["LH-SL"]}]}
```

**Model neden SQL yazmıyor?** Denedik: 10 sorunun yalnız 5'i doğru çıktı. Plan daha küçük bir iştir ve denetlenebilir.

**Dilbilgisi (GBNF):** `plan_grammar` tablonun sütunlarından bir kural listesi üretir. Model bu kuralların dışında tek harf yazamaz; olmayan bir sütun ya da "LH-XX" gibi olmayan bir kod uyduramaz.

## 4. Dosyalar

| Dosya | İşi |
|---|---|
| `rag/tables/data.py` | Sütunun türünü (sayı, tarih, metin) ve değer aralığını bulur |
| `rag/tables/plan.py` | İstem, dilbilgisi ve modelin planının denetimi |
| `rag/tables/query.py` | Planı SQL'e çevirir, çalıştırır, cevabı yazar |
| `storage/table_store.py` | Satırları SQLite dosyasına yazar, salt okunur açar |
| `services/tables.py` | Soru tabloya mı gitmeli, karar verir |

`query.py` içindeki `?` işaretleri önemlidir: `WHERE c4 = ?`. Değer SQL metnine yapıştırılmaz, ayrıca verilir. Böylece değerin içinde ne yazarsa yazsın komut gibi çalışmaz.

## 5. Büyük tabloda vektör yok

1000 satırdan uzun tabloda satırlar vektöre çevrilmez; yalnız sütunların özeti aranır. Önizlemede ilk 1000 satır görünür, ama hesap bütün satırlarla yapılır.

## 6. Cevap yanlışsa nasıl anlarım?

Her cevabın altında "Hesap: …" satırı var: hangi tablo, hangi koşul, kaç satır. Sayıları model yazmaz, veritabanı hesaplar; ama model soruyu yanlış anlayıp yanlış koşul seçebilir. Koşul sorduğun şey değilse soruyu daha açık yaz: "hatasız" yerine "hata kodu boş olan" gibi.

## 7. Sınırlar

- İki tabloyu birleştiren, standart sapma ya da "üst üste" isteyen sorular bu yolla hesaplanamaz.
- BİLGE bu yolu kullanmaz. 3B kullanır, ama Ollama dilbilgisini desteklemediği için planı bozuk çıkarsa soru olağan aramaya gider; 3B ile ölçüm yapılmadı.
- Kapsamda başka belgeler de seçiliyse tablo sorusu bazen tanınmaz (41 sorunun 4'ü). Yalnız tabloyu seçmek en iyisidir.
- Dosyayı bu sürümden önce yüklediysen silip yeniden yükle; satırlar yüklerken kaydedilir.
