# Faz 11: hız ölçümleri

Ölçüm betiği: `eval/runners/speed.py` (uygulamanın kendi servisleri, geçici veri klasörü). Ham sonuçlar `eval/results/speed/*.json`.
Ortam: Ollama 0.40.22, RTX 4050 Laptop (6 GB), 20 mantıksal çekirdek, `OLLAMA_NUM_PARALLEL` ayarsız, embedding `embeddinggemma` (Ollama), `num_ctx` 4096.

## F11.1 Temel ölçüm (değişiklikten önce)

### Yükleme (`f11_temel_ingest.json`, embedding modeli sıcak)

| Doküman | Sayfa | Parça (farklı) | Okuma | Parçalama | Embedding | Vektör yazma | Uygulamada toplam |
|---|---|---|---|---|---|---|---|
| `uzun_112_sayfa.pdf` (Q9) | 112 | 672 (168) | 0,16 sn | 0,00 | **13,42 sn** | 0,34 | 16,23 sn |
| `isg_kanunu_6331.pdf` | 28 | 168 (168) | 0,04 | 0,00 | 3,19 | 0,10 | 3,60 |
| İSG'nin ilk 10 sayfası, Word | 10 | 66 (66) | 0,03 | 0,00 | 1,30 | 0,08 | 1,70 |
| `taranmis.pdf` (OCR) | 4 | 17 (17) | **3,56** | 0,00 | 0,75 | 0,06 | 4,18 |
| Soğuk embedding modeli (yükleme + 1 metin) | | | | | **4,64 sn** | | |

- Süre embedding'de. Saniyede ~47 parça işleniyor.
- Q9 dosyası aynı kanun metninin dört kez tekrarı: 672 parçanın yalnız 168'i farklı. Aynı metin aynı vektörü verdiği için tekrarlar bir kez gömülebilir (F11.3). Bu kazanç tekrarsız gerçek bir dokümanda olmaz; o yüzden H1 ayrıca tekrarsız içerik üzerinden raporlanır.
- Embedding modeli bellekte değilse ilk yükleme ~4,6–5,6 sn ekliyor. Ollama varsayılanı 5 dk sonra modeli bellekten düşürüyor.

### Embedding paket ve eşzamanlılık taraması (112 sayfa, 672 parça)

| Ollama (varsayılan) | Süre | Parça/sn |
|---|---|---|
| paket 32 × 1 istek (bugünkü) | 14,34 sn | 46,9 |
| paket 64 × 1 | 15,31 | 43,9 |
| paket 128 × 1 | 14,71 | 45,7 |
| paket 32 × 2 | 14,00 | 48,0 |
| `OLLAMA_NUM_PARALLEL=4`, 32 × 4 (ayrı sunucu, 11500) | 11,82 | 56,8 |

Bütün ayarlarda vektörler bugünküyle birebir aynı (en büyük fark 0). Paket boyu ve eşzamanlı istek hızı değiştirmiyor. Ollama girdileri tek tek işliyor: her metin için ayrı bir tokenize çağrısı yapıyor. Bütün ayarları tek koşuda deneyen tarama iki kez Ollama'nın embedding çalıştırıcısını bu çağrıda düşürdü ("connection refused"); ayarlar tek tek koşunca düşmedi. `OLLAMA_NUM_PARALLEL=4` %15 kazandırıyor, makine ayarı değiştirmeye değmez.

### Embedding'i llama.cpp ile çalıştırma denemesi

Aynı model `llama-server --embedding` ile (`unsloth/embeddinggemma-300m-GGUF`, BF16, SHA-256 `95a1f284…fba08`, `C:\AI\embeddinggemma`):

| | Süre (672 parça) | Parça/sn |
|---|---|---|
| llama-server, paket 32 × 8 istek (`-np 8`) | **2,87 sn** | 234 |

Ollama'nın kendi dosyası llama.cpp'de açılmıyor ("wrong number of tensors; expected 316, got 314"). Tam modelin vektörleri Ollama'nınkine dik (kosinüs ~0,02): Ollama embeddinggemma'yı modelin son iki katmanı (dense projeksiyon) olmadan çalıştırıyor. Vektörler farklı olduğu için kapıdan geçmesi gerekiyor:

| Deney | R@1 | R@2 | R@4 | R@8 | MRR | Kapı |
|---|---|---|---|---|---|---|
| F8 dense (Ollama, bugünkü) | 0,70 | 0,89 | 0,95 | 0,98 | 0,818 | – |
| llama.cpp, dense | 0,68 | 0,88 | 0,93 | 0,96 | 0,801 | ✘ R@4 −0,02 |
| llama.cpp, görev önekleriyle | 0,65 | 0,88 | 0,93 | 0,98 | 0,788 | ✘ |
| llama.cpp, hibrit (kök 5, aday 10) | 0,68 | 0,86 | 0,95 | 1,00 | 0,808 | arama ✔ |
| llama.cpp, structure 700/70 | 0,72 | 0,86 | 0,91 | 0,95 | 0,814 | ✘ |
| llama.cpp, 600/60 | 0,67 | 0,82 | 0,88 | 0,95 | 0,770 | ✘ |

Arama kapısını geçen tek birleşim (llama.cpp + hibrit) üretim kapısında kaldı (3B, `rag_chat@v1`, hakem h2):

| | Puan | "Yok" | Yanlış "yok" | İlk token medyan |
|---|---|---|---|---|
| F8 3B (bugünkü) | 90/114 | 6/6 | 4/57 | 499 ms |
| llama.cpp + hibrit | 87/114 | **4/6** ✘ | 6/57 | 452 ms |

**Karar (K-36):** embedding Ollama'da kalır. llama.cpp yolu kodda seçenek olarak durur (`ADA_EMBEDDING_BACKEND=llamacpp`); bugünkü set ve istemle varsayılan olamaz. Yükleme hızı başka yoldan aranır (F11.3).

### Sohbet (`f11_temel_sohbet_analiz.json`, 3B, İSG kanunu)

| Durum | İlk token | Toplam |
|---|---|---|
| Soğuk (bütün modeller bellekten indirilmiş: uygulamanın ilk sorusu) | **9,11 sn** | 10,44 sn |
| Boşta (embedding modeli 5 dk'yı doldurup düşmüş) | **1,94 sn** | – |
| Sıcak (5 soru, medyan) | 0,45 sn | 1,48 sn (60,9 token/sn) |

### Doküman analizi (3B)

| Doküman | Sayfa | Bölüm | Toplam | Bölüm ortalaması | Rapor |
|---|---|---|---|---|---|
| `isg_kanunu_6331.pdf` | 28 | 10 | 94,1 sn | 6,12 sn | 20,48 sn (+ not birleştirme 12,2 sn) |
| `uzun_112_sayfa.pdf` | 112 | 40 | **298,0 sn** | 6,19 sn | 23,83 sn (+ not birleştirme 26,5 sn) |

Süre bölüm sayısıyla doğrusal: 40 bölüm × 6,2 sn = 248 sn. Bölüm süresinin çoğu not üretimi (200–380 token, saniyede ~61 token).

**Analizi hızlandırma denemesi** (İSG, ilk 4 bölüm, 3B):

| | Bölüm (28 sayfa) | 4 bölüm sırayla | 4 bölüm 2 paralel istek | 3B VRAM | Karakter/token |
|---|---|---|---|---|---|
| `num_ctx` 4096 (bugünkü) | 10 | 19,8 sn | 17,5 sn | 2792 MB | 2,67 |
| `num_ctx` 8192 | **5** | 25,7 sn | 21,7 sn | 3212 MB | 2,75 |

- Paralel istek %12 kazandırıyor: Ollama varsayılanında istekler sıraya giriyor. Ayar değiştirmeye değmez.
- 8192'de bölüm sayısı yarıya iniyor, bölüm başına süre 5,0 → 6,4 sn. Toplam not üretimi kısalıyor.
- `CHARS_PER_TOKEN` 2,5 tahmini gerçeğe (2,67–2,75) yakın; bütçe boşa harcanmıyor.
- Yalnız analizde 8192 kullanmak, her sohbet/analiz geçişinde modeli yeniden yükletir (Ollama'da `num_ctx` değişince model yeniden yüklenir). Önden analiz (F11.5) sohbetle iç içe çalışacağı için bağlam genel olarak 8192 yapılmalı → sohbet kapısı (F11.4).

### Darboğaz özeti

| Şikâyet | Ölçülen neden | Çözüm adımı |
|---|---|---|
| Uygulamanın ilk sorusu yavaş | Embedding (4,5 sn) + 3B (4,4 sn) yükü → ilk token 9,1 sn | F11.2 açılışta ısınma |
| Bir süre sonra soru yavaş | Embedding modeli 5 dk sonra bellekten düşüyor → 1,9 sn | F11.2 `keep_alive` |
| Yükleme yavaş | Embedding (saniyede ~47 parça); ilk yüklemede +4,6 sn model yükü; arayüz 1–3 sn geç görüyor | F11.2 ısınma, F11.3 tekrar eden parça, arayüz yoklaması |
| Taranmış belge yavaş | OCR tek çekirdekte sırayla (4 sayfa 3,6 sn) | F11.3 paralel OCR |
| Analiz çok yavaş | 40 bölüm × 6,2 sn; elle başlatılıyor | F11.4 büyük bölüm, F11.5 önden analiz |

## F11.2 Isınma ve bellekte tutma (`f11_2_isinma.json`)

Gerçek uygulama (`uvicorn`, geçici veri, port 8765) açıldı; 20 sn sonra 10 sayfalık Word yüklendi ve ilk soru soruldu; sonra 6 dk hiçbir şey yapılmadı ve bir soru daha soruldu.

| Ölçüt | Temel (F11.1) | F11.2 | Hedef |
|---|---|---|---|
| H6 · açılıştan 20 sn sonra ilk soru, ilk token | 6,6–9,1 sn | **0,69 sn** | ≤ 2 sn (iddialı ≤ 1 sn) ✔ |
| H8 · boşta kaldıktan sonra ilk token | 1,94 sn (embedding düşmüş) | **1,02 sn** (6 dk) | ≤ 1 sn · sınırda |
| H2 · Word bırakıldı → arayüzde "Hazır" | 1,7 sn işleme + 1–3 sn yoklama | **2,31 sn** | ≤ 3 sn ✔ |

- Ollama `/api/ps`: embeddinggemma ve 3B son kullanımdan 30 dk sonra bellekten düşecek (önce embedding 5 dk'da düşüyordu). 6 dk sonra ikisi de bellekteydi; kalan ~0,5 sn (sıcak 0,45 sn'ye göre) ekran kartının boşta güç durumundan uyanması. Bu, uygulamanın denetiminde değil.
- Isınma arka planda çalışıyor; sunucu 2,5 sn'de istek kabul ediyor, ısınma sürerken gelen soru modelin yüklenmesini bekler.

## F11.3 Yükleme hattı (`f11_3_yukleme.json`, embedding sıcak, OCR havuzu ısınmış)

| Doküman | Temel toplam | F11.3 toplam | Değişen | Hedef |
|---|---|---|---|---|
| `uzun_112_sayfa.pdf` (672 parça, 168'i tekil) | 16,23 sn | **3,90 sn** | tekrar eden parça bir kez gömülüyor | H1 ≤ 10 sn ✔ (iddialı ≤ 6 sn ✔) |
| `isg_kanunu_6331.pdf` (28 sayfa) | 3,60 sn | 3,59 sn | tekrar yok, aynı | – |
| `isg_10_sayfa.docx` | 1,70 sn | 1,56 sn | – | – |
| `taranmis.pdf` (4 sayfa OCR) | 4,18 sn (OCR 3,56) | **1,86 sn** (OCR 1,37) | 4 süreçli OCR havuzu | H3 ≤ 2 sn ✔ |
| Word → arayüzde "Hazır" (F11.2 koşusu) | 1,7 sn + 1–3 sn yoklama | **2,31 sn** | iş sürerken 400 ms yoklama (K-37) | H2 ≤ 3 sn ✔ |

- **Dürüst not (H1):** 112 sayfalık test dosyası İSG kanununun 4 kez art arda eklenmiş hâli; kazancın tamamı tekrar eden parçalardan. Tekrarsız 112 sayfalık bir dokümanda embedding hâlâ saniyede ~47 parça (Ollama sınırı, F11.1): ~670 parça için ~14 sn. Bunu kısaltmanın ölçülmüş tek yolu llama.cpp embedding'iydi; kapıyı geçemedi (K-36). Gerçek dokümanlarda da tekrar eden parça (üst bilgi, alt bilgi, tekrar eden tablo başlıkları) bir kez gömülür.
- Soğuk embedding yükü bu koşuda 1,79 sn (temel 4,64 sn; Ollama'nın dosya önbelleği sıcak). Uygulamada açılış ısınması (F11.2) bunu kullanıcıdan saklıyor.
- **Arama değişmedi:** `f11_3_esdeger` R@1 0,70 · R@2 0,89 · R@4 0,95 · R@8 0,98 · MRR 0,818, `index_version` `76426b043e74`; `f10_pdf_yolu` ile birebir aynı. Aynı metnin vektörü aynı olduğu için tekrarları bir kez gömmek sonucu değiştirmez.
- Paralel OCR'ın metni sırayla okunanla aynı (`test_taranmis_sayfalar_paralel_okunur_metin_ayni`). 3 sayfadan az taranmış sayfa süreç havuzuna gitmez (havuza gönderme maliyeti kazancı yer). Küçük resimler (logo, simge; < 120 bin piksel) zaten OCR'a girmiyordu (F10).

## F11.4 Sohbet kapısı: `num_ctx` 8192 (63 soru, hakem 8B)

Bağlam boyu analiz için büyütülürken sohbet de aynı bağlamla çalışacağı için (model yeniden yüklenmesin diye) 63'lük setle kapıdan geçirildi.

| Koşu | Puan | basit | sayı | çoklu | devam | "yok" doğru | yanlış "yok" | İlk token medyan |
|---|---|---|---|---|---|---|---|---|
| `f8_gen_3b` (4096, bugünkü) | 90/114 | 51/60 | 18/26 | 12/14 | 9/14 | 6/6 | 4/57 | 499 ms |
| `f11_gen_3b_ctx8192` | **90/114** | 51/60 | 18/26 | 12/14 | 9/14 | **6/6** | 4/57 | 457 ms |
| `f8_gen_8b` (4096, bugünkü) | 98/114 | 54/60 | 21/26 | 14/14 | 9/14 | 6/6 | 5/57 | 924 ms |
| `f11_gen_8b_ctx8192` | **98/114** | 54/60 | 21/26 | 14/14 | 9/14 | **6/6** | 5/57 | 973 ms |

- 3B'nin 63 cevabının 63'ü 4096 ile bayt bayt aynı: sohbet istemi 4096'ya zaten sığıyordu, bağlam boyu cevabı değiştirmiyor.
- 8B'de puan, kategori kırılımı ve "yok" sayıları birebir aynı; ilk token +49 ms (ölçüm gürültüsü sınırında).
- Kapı (§5.4) iki modelde de geçti → K-38: `num_ctx` varsayılanı 8192.

## F11.4 Analiz hızı ve kalitesi (`analysis_quality/`, 3B, hakem 8B)

Ölçüm `python -m eval.runners.analysis_quality`: her doküman geçici bir kütüphaneye yüklenir, analiz baştan üretilir (önbellek yok), rapor şu açılardan puanlanır:

- **geçerli atıf:** rapordaki `(s. N)` atıflarının dokümanda var olan sayfayı göstermesi;
- **destekli:** atıflı cümlenin içerik kelimelerinin o sayfada geçmesi;
- **kapsam:** 4096'lık bölümlemeye göre bölümlerden kaçının raporda atıf aldığı (112 sayfalık dosya İSG × 4 olduğu için "katlanmış" kapsam İSG'nin 28 sayfasına indirgenir).

| Koşu | Doküman | Süre | Bölüm | Geçerli atıf | Destekli | Kapsam |
|---|---|---|---|---|---|---|
| `f11_4_analiz` 4096 + notlar v1 (bugünkü) | İSG 28 s. | 94 sn | 10 | 16/16 | 16 | 0,2 |
| `f11_4_analiz` 8192 + notlar v1 | İSG 28 s. | 61 sn | 5 | 29/29 | 27 | 0,8 |
| `f11_4_analiz_notlar_v2` 8192 + notlar v2 | İSG 28 s. | **51 sn** | 5 | **34/34** | 34 | 0,6 |
| `f11_4_analiz` 4096 + notlar v1 (bugünkü) | 112 s. | 297,8 sn | 40 | 30/30 | 30 | 0,225 |
| `f11_4_analiz` 8192 + notlar v1 | 112 s. | 163,2 sn | 17 | 10/10 | 10 | 0,1 |
| `f11_4_analiz_notlar_v2` 8192 + notlar v2 | 112 s. | **122,3 sn** | 17 | **53/53** | 53 | **0,425** |

- **Karar (K-38):** `num_ctx` 8192 ve not şablonu `doc_notes@v2` varsayılan. 112 sayfa 298 → 122 sn (H4 ≤ 150 sn ✔), 28 sayfa 94 → 51 sn.
- `doc_notes@v2` (en çok 260 token, 3–6 madde, madde başına ≤ 20 kelime): notlar kısa olduğu için yoğunlaştırma turu gerekmiyor ve rapor istemine daha çok bölüm sığıyor. v1 notlarıyla 8192'de 112 sayfanın raporu yalnız 10 atıf ve 0,1 kapsamla kalmıştı (uzun notlar yoğunlaştırılırken atıflar düşüyordu); v2 ile 53 atıf, kapsam 0,425.
- Atıf geçerliliği her koşuda %100 (ölçüt ≥ %95 ✔). 8B hakem her karşılaştırmada ESIT/ESIT: kalite bugünkünden kötü değil.
- **Bölümlerin eşzamanlı üretimi yapılmadı:** 8B, bağlam 8192'de toplam 6,8 GB, GPU'da 3,6 GB (geri kalanı RAM'de); paralel üretim `OLLAMA_NUM_PARALLEL` ister, bu kullanıcının Ollama kurulumunu değiştirir ve 6 GB VRAM'de her yuva KV önbelleğini büyütür. Gerekli de olmadı: H4 tek yuvayla geçti.
- **Bölüm notlarının arayüze akışı yapılmadı:** analiz zaten "Bölüm i / n" ilerlemesini anlık bildiriyor; notların kendisini göstermek Faz 12'nin analiz ekranına (F12.5) bırakıldı, orada da gerek görülmedi (rapor akışla geliyor).
- 8B VRAM: bağlam 4096'da 6,2 GB toplam / 3,6 GB GPU, 8192'de 6,8 GB / 3,6 GB GPU. GPU payı değişmedi; fark RAM'de.

## F11.5 Önden analiz (`f11_5_onden.json`, gerçek uygulama, 3B)

`python -m eval.runners.speed --label f11_5_onden --parts prefetch`: uygulama geçici veri klasörüyle 8766 portunda açılır, ısınma bitince İSG (28 sayfa) yüklenir; analiz arka planda başlayınca bir soru sorulur, sonra analizin kendiliğinden "hazır" olması beklenir.

| Ölçüt | Sonuç | Hedef |
|---|---|---|
| Yükleme → "Hazır" | 4,13 sn | – |
| Yükleme → önden analiz başladı | 4,15 sn | kendiliğinden |
| Analiz sürerken sorulan soru, ilk token | **0,70 sn** | ≤ H7 + 0,3 sn (0,73 + 0,3) ✔ |
| Yükleme → analiz hazır (soru araya girdiği hâlde) | **57,7 sn** | H5: kendiliğinden hazır ✔ |
| Analiz bittikten sonra sıcak soru, ilk token | 0,73 sn | – |

- Soru gelince önden analizin model akışı iptal edilir (`interactive()`), bu yüzden soru beklemez: ilk token sıcak değerle aynı.
- Kesilen analiz, kullanıcı işi bitip 3 sn sessizlik olunca kaldığı yerden sürer: bitmiş bölüm notları bellekte durur, yeniden üretilmez. 28 sayfanın analizi tek başına 51 sn (F11.4); sorunun araya girmesi ~7 sn ekledi.
- BİLGE etkinse önden analiz çalışmaz (3B'yi yüklemek BİLGE'yi GPU'dan atardı). 30 sayfadan uzun dokümanlar sıraya girmez (`ADA_ANALYSIS_PREFETCH_MAX_PAGES`).
