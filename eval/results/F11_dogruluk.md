# Faz 11: doğruluk ölçümleri

Hız ölçümleri `F11_hiz.md` dosyasında. Bu dosya Faz 11'in doğruluk tarafını tutar: çok biçimli ölçüm seti (F11.6) ve kapılı deneyler (F11.7). Kapı (PLAN §5.4): Recall@4 en çok 0,01 düşebilir, 3B puanı düşmez (±2), "yok" soruları 6/6 kalır; Faz 11'de buna H1 ve H7'nin bozulmaması eklendi.

## F11.6 Çok biçimli doğruluk seti

63 soruluk set yalnız iki metinli PDF'ten geliyordu (v1 mirası). Faz 10'da eklenen biçimler için ayrı bir set kuruldu.

**Dokümanlar** (`python -m eval.runners.multiformat build`; kurgusal içerik, her üretimde aynı metin ve sayılar; dosyalar depoda):

| Doküman | Biçim | İçerik | Soru |
|---|---|---|---|
| `personel_yonetmeligi.docx` | Word | başlıklar, liste, izin tablosu | 9 + 1 "yok" |
| `sulama_projesi.pptx` | PowerPoint | 7 slayt, bütçe tablosu, sensör grafiği, konuşmacı notu | 8 + 1 "yok" |
| `satis_raporu.xlsx` | Excel | iki sayfa: aylık satışlar (36 satır), bölge ekipleri | 7 + 1 "yok" |
| `taranmis_genelge.pdf` | taranmış PDF | metin katmanı yok, hafif eğik; yalnız OCR ile okunur | 7 + 1 "yok" |

**Soru seti:** `eval/datasets/test_seti_cok_bicim.csv`, 35 soru: 31 cevaplı (basit 8, sayı 18, çoklu 5) ve 4 "yok". `multiformat check`, her kanıtın uygulamanın okuduğu doğru dokümanın bir parçasında birebir geçtiğini denetler: eşleşmeyen kanıt 0. Excel'de kanıt, satırın uygulamadaki biçimidir (`Ay: Mart · Bölge: İzmir · …`); tablo okuma hatası doğrudan ölçülür.

Koşturmak için mevcut betiklerin hepsine `--set cok_bicim` eklendi (`eval/common.py` `QA_SETS`).

### Temel sonuç (bugünkü varsayılanlar: dense arama, `rag_chat@v1`, bağlam 8192)

Arama (`f11_6_cok_bicim_arama`): 21 parça, **R@1 0,90 · R@2 0,97 · R@4 1,00 · MRR 0,944**. Bütün kanıtlar ilk 4 parçada.

| Koşu | Puan | basit | sayı | çoklu | "yok" doğru | yanlış "yok" | İlk token medyan |
|---|---|---|---|---|---|---|---|
| `f11_6_gen_3b` | **59/62** | 14/16 | 36/36 | 9/10 | 4/4 | 0/31 | 430 ms |
| `f11_6_gen_8b` | **62/62** | 16/16 | 36/36 | 10/10 | 3/4 | 0/31 | 633 ms |

- 3B'nin iki hatası Word dokümanında: babalık izni "5 iş günü" dedi (doğrusu on iş günü), fazla çalışma ücretini "%150" diye yazdı (doküman "yüzde elli fazlası" diyor; anlamca aynı, hakem yarım puan verdi).
- Excel'in 18 sayı sorusu iki modelde de tam puan: satırların sütun adlarıyla yazılması (F10.3) tablo sorularını çözüyor.
- Taranmış genelgede OCR'dan gelen metinle bütün sorular doğru.
- 8B'nin tek hatası bir "yok" sorusu: taranmış genelgede olmayan tatbikat bütçesini sorunca **başka dokümandaki** (sulama projesi) bir bütçeyi verdi. Kapsam dört dokümanın hepsi olduğunda görülen bir doküman karıştırma hatası; 3B bu soruyu doğru "yok" dedi.
- Set 63'lük setten kolay (kısa, düzenli dokümanlar). Asıl değeri, Faz 11 deneylerinin biçimlere etkisini görmek ve gerilemeyi yakalamak.
