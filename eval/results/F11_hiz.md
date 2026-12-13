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
