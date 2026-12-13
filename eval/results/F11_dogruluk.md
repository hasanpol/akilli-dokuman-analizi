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

## F11.7 Doğruluk deneyleri (kapılı, tek değişken)

Taban: bugünkü varsayılanlar (dense arama, `embeddinggemma`, recursive 500/50, `rag_chat@v1`, bağlam 8192). 63'lük sette arama `f11_3_esdeger` (R@1 0,70 · R@2 0,89 · R@4 0,95 · MRR 0,818), üretim `f11_gen_3b_ctx8192`; çok biçimli sette `f11_6_*`. Hakem 8B. Bütün koşular `eval/results/runs/` altında.

### Arama

| Deney | Set | R@1 | R@2 | R@4 | MRR | @4 bulunamayan |
|---|---|---|---|---|---|---|
| taban | 63 | 0,70 | 0,89 | 0,95 | 0,818 | 2, 43, 57 |
| (b) structure 700/70 | 63 | 0,79 | 0,84 | 0,95 | 0,849 | 2, 15, 21 |
| (c) `bge-m3` | 63 | 0,77 | 0,91 | **0,93** | 0,849 | 2, 33, 43, 57 |
| (c) `qwen3-embedding:0.6b` | 63 | 0,61 | 0,79 | **0,91** | 0,752 | 2, 30, 43, 56, 57 |
| (c) `qwen3` + sorgu talimatı | 63 | 0,68 | 0,86 | 0,95 | 0,802 | 2, 43, 57 |
| taban | çok biçim | 0,90 | 0,97 | 1,00 | 0,944 | – |
| (b) structure 700/70 | çok biçim | 0,87 | 0,97 | 1,00 | 0,927 | – |
| (c) `bge-m3` | çok biçim | 1,00 | 1,00 | 1,00 | 1,000 | – |
| (c) `qwen3-embedding:0.6b` | çok biçim | 0,84 | 0,97 | 1,00 | 0,914 | – |
| (c) `qwen3` + sorgu talimatı | çok biçim | 0,97 | 1,00 | 1,00 | 0,984 | – |

Sorgu talimatı: `Instruct: Given a question, retrieve relevant passages that answer the question\nQuery: ` (modelin önerdiği biçim). (a) aramayı değiştirmez; yalnız bulunan parçanın metnini uzatır.

### Üretim (3B)

| Deney | Set | Puan | basit | sayı | çoklu | devam | "yok" | yanlış "yok" | durmayan | İlk token medyan |
|---|---|---|---|---|---|---|---|---|---|---|
| taban | 63 | 90/114 | 51/60 | 18/26 | 12/14 | 9/14 | 6/6 | 4/57 | 0 | 457 ms |
| (a) komşu parça ±1 | 63 | 92/114 | 53/60 | 21/26 | 12/14 | **6/14** | 6/6 | 4/57 | **2** | **802 ms** |
| (b) structure 700/70 | 63 | **86/114** | 51/60 | 18/26 | 12/14 | 5/14 | 6/6 | **8/57** | 0 | 632 ms |
| (c) `qwen3` + talimat | 63 | 93/114 | 51/60 | 20/26 | 14/14 | 8/14 | **5/6** | **7/57** | 0 | 594 ms |
| taban | çok biçim | 59/62 | 14/16 | 36/36 | 9/10 | – | 4/4 | 0/31 | 0 | 430 ms |
| (a) komşu parça ±1 | çok biçim | 60/62 | 14/16 | 36/36 | 10/10 | – | 4/4 | 0/31 | 0 | 598 ms |
| (b) structure 700/70 | çok biçim | 62/62 | 16/16 | 36/36 | 10/10 | – | 4/4 | 0/31 | 0 | 546 ms |
| (c) `qwen3` + talimat | çok biçim | 59/62 | 16/16 | 34/36 | 9/10 | – | 4/4 | 0/31 | 0 | 518 ms |

### Yükleme süresi (embedding modeli, `speed --parts ingest`, `f11_7c_*_yukleme.json`)

| Model | 112 s. (H1) | 28 s. | Word 10 s. | Soğuk model yükleme |
|---|---|---|---|---|
| `embeddinggemma` (taban) | 4,37 sn | 4,46 sn | 1,95 sn | 2,18 sn |
| `bge-m3` | 4,72 sn | 4,58 sn | 1,91 sn | 2,39 sn |
| `qwen3-embedding:0.6b` | 5,00 sn | 4,33 sn | 1,96 sn | 5,10 sn |

Üç modelin hızı aynı sınıfta: darboğaz modelin boyu değil, Ollama'nın paketleri sırayla işlemesi (F11.1).

### Kararlar (K-40)

- **(a) Komşu parça: varsayılan olmadı.** Puan +2 (tolerans içinde), ama ilk token 457 → 802 ms (H7 ≤ 0,6 sn bozuldu), devam soruları 9 → 6 ve iki cevap durmadı: uzayan bağlam 3B'yi dağıtıyor. Kod `ADA_CONTEXT_NEIGHBORS` (varsayılan 0) seçeneği olarak kaldı; 8B ya da daha büyük bağlamlı modelle yeniden denenebilir.
- **(b) structure 700/70: varsayılan olmadı.** Çok biçimli sette 62/62 ama 63'lük sette 90 → 86 ve yanlış "yok" 4 → 8. R@1 yükselse de R@2 düşüyor (0,89 → 0,84): ikinci sıradaki kanıt kayboluyor.
- **(c) Embedding: `embeddinggemma` kaldı.** `bge-m3` R@4'te 0,02 düştü (kapı 0,01). `qwen3` talimatsız 0,91. `qwen3` + talimat aramada eşit, puanda +3, ama "yok" 5/6 (kapı 6/6), yanlış "yok" 4 → 7 ve ilk token +137 ms. Ayrıca değişiklik bütün kütüphanenin yeniden indekslenmesini ve kullanıcının yeni model indirmesini gerektirirdi.
- **(d) Yeniden sıralayıcı: yapılmadı.** Ölçüt "(a)–(c) yetmezse ve ek süre ≤ 300 ms ise". 3B'nin sıcak ilk token'ı 457 ms, H7 sınırı 600 ms: kalan pay ~140 ms. 10 adayı çapraz kodlayıcıyla sıralamak CPU'da bunun üstünde. GPU'da ise sohbet modeliyle 6 GB VRAM'i paylaşır. Ayrıca Ollama yeniden sıralayıcı sunmuyor; PyTorch ve ~1 GB model gibi yeni bir bağımlılık gerekirdi. 63'lük sette R@4 0,95, R@8 0,98: kalan hataların çoğu arama değil, modelin cevabı (kanıt kaynakta 54/57).
- **Sonuç:** Faz 11'in doğruluk deneylerinden hiçbiri kapıyı geçmedi; varsayılanlar değişmedi. En umut verici yön, çok biçimli sette açık kazanç gösteren structure 700/70 ve `bge-m3`'ün R@1'i. İkisi de 63'lük sette kapıyı geçemedi.
