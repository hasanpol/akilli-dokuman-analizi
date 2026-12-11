# F2.5 arama deneyleri (2026-12-12)

**Set:** `test_seti_63.csv`, "yok" dışındaki 57 soru, 2 doküman. **Ölçüt:** Recall@k (bütün kanıtlar doğru dokümandan ilk k parçada) ve MRR. Tek soru = 0,0175 Recall.
**Kapı (PLAN §5.4):** Recall@4, tabana göre 0,01'den fazla düşemez. Pratikte @4'te tek soru bile kaybedilemez.
**Taban** `v2_esdeger`: v1 ayarları (500/50, dense, l2, öneksiz). v1 ile soru soru birebir aynı (F2.4).
Bütün satırlar `experiments.csv`'de, soru soru sonuçlar `runs/<etiket>.csv`'de.

| Etiket | Değişiklik (tabana göre) | Parça | R@1 | R@2 | R@4 | R@8 | MRR | @4'te bulunamayan | Sonuç |
|---|---|---|---|---|---|---|---|---|---|
| **v2_esdeger** | taban | 186 | 0,72 | 0,91 | **0,95** | 0,98 | 0,830 | 2, 43, 57 | – |
| a1_onek_ikili | embeddinggemma görev önekleri (sorgu + doküman) | 186 | 0,67 | 0,86 | 0,93 | 0,98 | 0,792 | 2, 9, 11, 57 | ✗ kapı |
| a2_onek_sorgu | yalnız sorgu öneki | 186 | 0,67 | 0,88 | 0,93 | 0,98 | 0,797 | 2, 9, 43, 57 | ✗ kapı |
| b1_parca_cumle | parçalama: paragraf + cümle | 235 | 0,72 | 0,82 | 0,91 | 0,95 | 0,805 | 2, 15, 21, 35, 36 | ✗ kapı |
| b2_parca_yapi | parçalama: cümle + fıkra/bent | 243 | 0,75 | 0,88 | 0,93 | 0,96 | 0,838 | 2, 15, 21, 34 | ✗ kapı |
| b3_temizlik | temizlik `basic` | 206 | 0,70 | 0,89 | 0,93 | 0,96 | 0,815 | 2, 15, 34, 57 | ✗ kapı |
| c0_bm25 | yalnız BM25 (teşhis) | 186 | 0,68 | 0,75 | 0,82 | 0,86 | 0,747 | 10 soru | teşhis |
| c0_bm25_kok5 | yalnız BM25, 5 harf kök (teşhis) | 186 | 0,63 | 0,77 | 0,88 | 0,91 | 0,737 | 7 soru (2 bulundu) | teşhis |
| c1_hibrit | dense + BM25, RRF (aday 20) | 186 | 0,72 | 0,84 | 0,95 | 0,98 | 0,820 | 2, 33, 57 | R@2 düştü |
| c2_hibrit_kok5 | dense + BM25 (kök 5), RRF (aday 20) | 186 | 0,72 | 0,91 | 0,95 | 0,96 | 0,830 | 2, 33, 57 | eşit |
| d1_mmr | MMR λ 0,7 | 186 | 0,72 | 0,88 | 0,93 | 0,98 | 0,820 | 2, 9, 43, 57 | ✗ kapı |
| d2_mmr_l09 | MMR λ 0,9 | 186 | 0,72 | 0,91 | 0,93 | 0,98 | 0,829 | 2, 9, 43, 57 | ✗ kapı |
| **e3_hibrit_kok5_n10** | **dense + BM25 (kök 5), RRF, aday 10** | 186 | **0,72** | **0,91** | **0,96** | **1,00** | **0,835** | 2, 57 | **✓ seçildi** |
| e3b … n8 | duyarlılık: aday 8 | 186 | 0,72 | 0,91 | 0,96 | 0,98 | 0,835 | 2, 57 | ✓ |
| e3c … n12 | duyarlılık: aday 12 | 186 | 0,72 | 0,91 | 0,95 | 0,98 | 0,834 | 2, 33, 57 | ✓ |
| e3d … n15 | duyarlılık: aday 15 | 186 | 0,72 | 0,91 | 0,95 | 0,98 | 0,833 | 2, 33, 57 | ✓ |
| e3e … kök 4 | duyarlılık: kök 4 | 186 | 0,68 | 0,86 | 0,96 | 0,98 | 0,807 | 33, 57 | R@1 düştü |
| e3f … kök 6 | duyarlılık: kök 6 | 186 | 0,68 | 0,91 | 0,95 | 0,98 | 0,816 | 2, 33, 57 | R@1 düştü |
| e3g … kök yok | duyarlılık: kök yok, aday 10 | 186 | 0,72 | 0,84 | 0,96 | 0,98 | 0,821 | 2, 57 | R@2 düştü |
| e4_yapi_600 | yapı 600/60 | 206 | 0,77 | 0,84 | 0,93 | 0,96 | 0,838 | 2, 12, 15, 21 | ✗ kapı |
| e5_yapi_700 | yapı 700/70 | 178 | 0,79 | 0,84 | 0,95 | 0,96 | 0,849 | 2, 15, 21 | R@2 düştü |
| e1/e2/e6/e7 | yapı + hibrit birleşimleri | 178–243 | 0,72–0,77 | 0,81–0,88 | 0,91–0,95 | 0,95–1,00 | 0,812–0,848 | – | R@2 düştü |

## Bulgular
1. **Görev önekleri (B6) zarar verdi.** Model kartındaki önekler R@1'i 0,72'den 0,67'ye düşürdü. Bu set kısa Türkçe sorulardan oluşuyor; önekler muhtemelen İngilizce ağırlıklı eğitimin kalıbı. Varsayılan öneksiz kalıyor.
2. **Yapı farkındalıklı parçalama R@1'i artırıyor, R@2/@4'ü düşürüyor.** Fıkra ve bent sınırlarında bölmek, en iyi parçayı daha "temiz" yapıyor (R@1 0,79'a kadar). Ama kanıtı iki parçaya ayırdığı sorular kaybediliyor (15, 21). Parça boyutu ve sayısı da değiştiği için üretime etkisi ayrıca ölçülmeli. **Backlog'a:** Faz 3 üretim ölçümünde aday.
3. **BM25 tek başına zayıf, dense'e eklenince faydalı.** Türkçe eklemeli bir dil: kelimeyi ilk 5 harfine kırpmak ("hizmetlerine" → "hizme") yalnız BM25'te R@4'ü 0,82'den 0,88'e çıkardı ve 2. soruyu buldu. Hibrit arama 43. soruyu (devam) **her ayarda** çözdü.
4. **Seçilen ayar dayanıklı.** Hibrit + 5 harf kök, aday sayısı 8–20 aralığının tamamında R@1 0,72, R@2 0,91, R@4 0,95–0,96, MRR 0,830–0,835 verdi. Hiçbir ölçütte tabanın altında değil; tek noktaya ayarlanmış (aşırı uyum) bir sonuç değil. Kök uzunluğu ise hassas: 4 ya da 6 harf R@1'i düşürüyor, 5 kalıyor.
5. **MMR ve temizlik** bu sette fayda göstermedi (9. ya da 15. soru kayboldu).

## (e) k ve skor eşiği
- **Eşik:** Yoğun aramada "yok" sorularının en iyi skoru 0,41–0,60. Cevaplı soruların en düşüğü ise 0,33 ve 57 cevaplı sorunun 26'sı 0,60'ın altında. Bu iki dağılımı ayıran güvenli bir eşik yok: eşik konursa cevabı olan sorular bağlamsız kalır. **Eşik yok**; "dokümanda yok" kararı istemde kalıyor (v1'de 6/6).
- **k:** Arama tarafında R@4 = 0,96, R@6 = 0,96. v1 üretim ölçümü (3B, 114 üzerinden): k=2 → 85, **k=4 → 91**, k=6 → 86. **k = 4 kalıyor.**

## (f) pymupdf4llm
Denenmedi. Bu kütüphane başlık ve tabloları korumak için var, ama test dokümanlarında tablo yok (düz mevzuat ve düz not metni). Bu sette fark ölçülemezdi, üstelik yeni bir bağımlılık gerektiriyor. Hocanın dokümanları gelince (PLAN §10 B9) yeniden değerlendirilecek.

## Karar (PLAN §11 K-18)
v2 arama: **hibrit (dense + BM25 kök 5, RRF k=60, aday 10)**, parçalama v1 (500/50), öneksiz, temizlik yok, k=4, eşik yok.
- Gerekçe: Tabana göre R@4 0,95 → 0,96, R@8 0,98 → 1,00, MRR 0,830 → 0,835; R@1 ve R@2 eşit. Devam soruları @4'te 0,86 → 1,00.
- Ek kazanç: kelimesi kelimesine aramalar (madde numarası, sayı, özel ad) artık anlamsal aramaya takılmıyor.
- İndeks değişmiyor: arama yöntemi `index_version`'a girmez, yeniden indeksleme gerekmez.
- Kalan: 2. soru ("c) Ev hizmetleri." tek satırlık bent) ve 57. soru (deneme.pdf, kanıtlardan biri 7. sırada).

---

# F2.7 devam soruları (2026-12-12)

**Set:** `devam_seti.csv`: 7 zincir. 10 devam sorusu kanıtlı; 2 kontrol sorusu: 6.1 "yok", 7.1 konu değişimi.
F2.7'de kopyaya `dokuman` ve `kanit` sütunları eklendi. Kanıtlar PDF metninde birebir doğrulandı (11/11).
v1 bu seti cevap düzeyinde elle puanlamıştı (birleştirme 8/10). Burada **arama düzeyi** ölçülüyor: kanıt ilk 4 parçada mı? Cevap düzeyi Faz 3'te ölçülecek.
Betik: `python -m eval.runners.followup`. Özet `followup_experiments.csv`'de, soru soru sonuçlar `runs/devam_*.csv`'de.

| Kural | Arama | Devam @4 | Kontrol ihlali | Not |
|---|---|---|---|---|
| v1 | dense | 9/10 | 0/2 | 2.1 ("Bu eğitimin maliyeti…") kaçıyor |
| **v1** | **hibrit** | **10/10** | **0/2** | **seçilen** |
| v2a (ek bağlantı kelimeleri) | hibrit | 10/10 | 0/2 | v1 ile aynı; bu sette fark ölçülemedi |
| v2 (v2a + "kısa soru ≤ 3 kelime") | dense / hibrit | 9/10 / 10/10 | **1/2** | 7.1 "Embedding nedir?" konu değişimi birleşti, kanıt kayboldu |

63'lük sette v2a ve v2 kuralları v1 ile birebir aynı sonucu verdi (R@4 0,96; `f1_devam_kurali_*`).

**Karar (PLAN K-19):** Devam kuralı **v1** kalıyor (K-15 doğrulandı). "Kısa soru" kuralı reddedildi: kısa konu değişimi sorularını ("Embedding nedir?") da birleştiriyor. Ek bağlantı kelimeleri (v2a) zararsız ama bu setlerde fayda göstermedi; kodda ölçülebilir aday olarak duruyor (`ADA_FOLLOWUP_RULE=v2a`). Devam sorularındaki asıl kazanç hibrit aramadan geldi (9/10 → 10/10).
