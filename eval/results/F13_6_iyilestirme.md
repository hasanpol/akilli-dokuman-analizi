# F13.6: ÇÜ mevzuat testi iyileştirme deneyleri (16 Aralık 2026)

Ölçüm seti: 116 senaryonun 82 geliştirme sorusu, yalnız `ministral-3:8b`. Saklı 34 soru okunmadı; onlar F13.7'de puanlanacak. Puan elle, 0–100 (ölçüt: `eval/README.md`).

## Sonuç

| | Temel (`mevzuat_temel`) | Ara (`mev_v3c`) | **Son (`mev_son`)** |
|---|---|---|---|
| Ortalama puan | 37,0 | 61,5 | **67,0** |
| Başarılı / Kısmen / Başarısız | 11 / 30 / 41 | 27 / 39 / 16 | **30 / 40 / 12** |
| Personel · Öğrenci | 29,8 · 36,7 | 59,5 · 64,5 | 68,3 · 71,0 |
| İleri · Çok turlu · Kandırmaca | 41,4 · 21,7 · 65,7 | 64,3 · 25,0 · 63,6 | 65,0 · 21,7 · 60,3 |
| Belgede varken "yok" (soru) | 27 | 11 | **1** |
| "Yanlış bilgi" sayılan soru | 11 | 16 | **21** |
| Kaynak numarası taşıyan cevap | 0/91 | 72/91 | 85/91 |
| Cevap süresi (medyan) | 6,6 sn | 18,6 sn | 27,7 sn |

55 soruda puan arttı (5'ten fazla), 10 soruda düştü.

**Okurken dikkat:**
- Puanı veren, değişiklikleri yapan ajandır ve hangi koşuyu puanladığını biliyordu. İstem bu 82 soruya bakılarak yazıldı. Bu yüzden gerçek kazancı saklı 34 soru gösterecek (F13.7); daha düşük çıkması beklenir.
- Kazancın bedeli var: model artık "yok" demek yerine cevap veriyor, bu da bazen yanlış bilgi oluyor (11 → 21 soru).
- Çok turlu ve kandırmaca soruları iyileşmedi.

## Son ayar takımı (mevzuat)

`.env.example` dosyasında hazır durur, varsayılan değildir.

| Ayar | Varsayılan | Mevzuat takımı |
|---|---|---|
| Parçalama | recursive 500/50 | `article` 1200/100: madde, tablo ve numaralı başlıklardan böler; her parça kendi madde adını taşır |
| Embedding metni | yalnız parça | modelin önerdiği önekler + `belge adı \| madde adı` |
| Yürürlükten kalkmış belge | aranır | başka belgenin "yürürlükten kaldırılmıştır" dediği belge aranmaz |
| 8B'ye giden parça | 4 | 12 |
| 8B istemi | `rag_chat@v1` | `rag_chat@v3` (kaynak numaralı) |

## Neden varsayılan değil? (kapı, PLAN §5.4)

Arama kapısı geçti: 63'lük sette R@4 0,95 → **1,00**, MRR 0,818 → 0,863; çok biçimli sette R@4 1,00 (R@1 0,90 → 0,87).

Üretim kapısı (hakem 8B, h2):

| Koşu | Puan (114) | "yok" doğru | yanlış "yok" | İlk token (medyan) |
|---|---|---|---|---|
| 3B bugünkü varsayılan | 90 | 6/6 | 4/57 | 457 ms |
| 3B yeni parçalar, 4 parça | **84** | **5/6** | 5/57 | 740 ms |
| 3B, 3 parça | puanlanmadı | 4/6 | 5/57 | 666 ms |
| 3B, 2 parça | puanlanmadı | 5/6 | 5/57 | 580 ms |
| 3B, 4 parça, `rag_chat@v2d` | puanlanmadı | 5/6 | 0/57 | 747 ms |
| 8B bugünkü varsayılan | 98 | 6/6 | 5/57 | 973 ms |
| 8B ara istem (v3e) | 103 | **5/6** | 0/57 | 4202 ms |
| **8B son istem** (`rag_chat@v3`, 24 katman) | **105** | **4/6** | 0/57 | 4802 ms |

Çok biçimli sette (62 puan) 8B 62 → **56**, "yok" 3/4 (değişmedi); ilk token 633 → 2529 ms.

Parçalama bütün kütüphane için ortaktır; 3B'yi bozduğu için genel varsayılan olamaz. 8B'nin 63'lük puanı yükseliyor ama "yok" kuralı 6/6 değil ve Word/Excel sorularında geriliyor. Takım bu yüzden yalnız mevzuat testi içindir (K-42).

## Denemeler (sırayla)

1. **Arama keşfi** (82 sorunun referans alıntıları ilk k parçada mı, ortalama): taban 0,29 (k=4). Madde parçaları + başlık + önek + yürürlük filtresi 0,48 (k=4), 0,63 (k=8), 0,67 (k=10), 0,69 (k=12).
2. **Elenen arama fikirleri:** hibrit arama, `bge-m3` ve `qwen3-embedding` belirgin kazanç vermedi. 8B ile soruyu yeniden yazma 8,9 sn, varsayımsal cevapla arama (HyDE) 16,9 sn ekledi, kazanç yok. Bulunan maddeyi bütünüyle ekleme alıntıları artırıyor (0,73) ama istemi ~11 bin karaktere çıkardığı için uygulanmadı.
3. **İstem:** v3a, v3b küçük deneme (14 soru); v3c tam tur (61,5). Eksiği: ilgili kural varken "yok" deyip açıklama eklemesi.
4. **v3d + 12 parça** (takılan 28 soru): 43 → 57. Yan etki: her soruya "Evet, şuna bağlı" diye başlıyor. v3e, v3f, v3h küçük denemelerde kaldı.
5. **v3g** (tam tur `mev_v3`; yalnız P ve Ö puanlandı: 67,0 ve 62,1): "açık evet ya da hayır de" kuralı ters tepti, sekiz öğrenci sorusunda doğru bilgiye yanlış "Hayır" ile başladı.
6. **Son istem** = v3g'den bu kural çıkarılmış hâli, `rag_chat@v3`. Sekiz sorunun yedisi hızlı denemede düzeldi; tam tur 67,0.

Ara istemlerin (v3a, b, d–h) dosyaları depoda tutulmadı; `rag_chat@v3c` tam turu ölçüldüğü için duruyor.

## Hız ve GPU belleği

Ollama 6 GB kartta 8B'nin yalnız %54'ünü GPU'ya koyuyor. Katman sayısı elle verilebilir (`ADA_OLLAMA_8B_NUM_GPU`), ~4600 tokenlik istemle:

| Katman | Üretim | İstem okuma | Kullanılan bellek (6141 MiB) |
|---|---|---|---|
| Ollama karar verir | 7,8 tok/sn | 1150 tok/sn | 4373 MiB |
| **24** | 12,0 | 1350 | 5016 MiB |
| 26 | 13,9 | 1450 | 5328 MiB |
| 28 | 15,9 | 1564 | 5626 MiB |

Yukarıdaki tam turlar 28 katmanla koştu. Son kapı koşusunda 28 katman belleği taşırdı (`CUDA error: out of memory`) ve model çöktü; önerilen değer bu yüzden **24**. 24 katmanla cevaplar 28'e göre yaklaşık dörtte bir yavaş üretilir.

## Kalan zayıflıklar

- **Benzer kuralların karışması:** tek fakültenin (YADYO, İlahiyat) kuralı genel kural gibi yazılıyor.
- **Tablo ve hesap soruları:** puan paylaşımı hesabı hiçbir koşuda doğru çıkmadı.
- **Çok turlu sorular:** önceki mesajlardaki bilgiler (sınıf, ortalama, alan) cevapta kullanılmıyor ya da yanlış kurala bağlanıyor.
- **Yönlendirici soru:** "…, değil mi?" diye sorulan yanlış bir varsayımı son istem doğruladı (temelde bu hata yoktu).
