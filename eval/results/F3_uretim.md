# F3.7 Üretim (cevap) ölçümü

63 soru (57 cevaplanabilir + 6 "dokümanda yok"), iki PDF, gerçek `ChatService` hattı, sıcaklık 0, seed 42. Devam sorularında önceki sorular aynı sohbette sorulur. Puan 0/1/2, toplam 114 üzerinden (v1 ile aynı ölçek). Komutlar: `python -m eval.runners.generation run|judge|calibrate|report` (proje kökünde). Soru soru sonuçlar: `runs/gen_*.csv`; özet: `generation_summary.csv`.

## Puanlama: 8B hakem ve kalibrasyonu
- "Yok" soruları ve yanlış "yok" cevapları kuralla puanlanır (`is_not_found`, F3.5). Kalanları Ministral 8B hakem puanlar.
- Hakem, v1'in **elle puanlanmış 456 cevabında** sınandı (8 yapılandırma × 57 soru).

| Hakem istemi | Tam uyum | Cohen κ | Ağırlıklı κ | Toplam farkı (elle → hakem) |
|---|---|---|---|---|
| h1 (genel ölçüt) | %88 | 0,71 | 0,90 | +3 … +9 (insanın "1"lerinin 47/55'ine 2 verdi) |
| **h2** (önce önemli öğeleri say, eksik öğe = 1) | %88 | **0,73** | **0,90** | 8 yapılandırmanın 7'sinde −1 … +3 (`istem_kaynakli_3b` +7); kapı tabanları birebir: 3B 91/91, 8B 97/97 |

Seçilen: **h2**. Sınırlılık: hakem "kısmen doğru" ayrımında hâlâ zayıf (insanın 1'lerinin 31/55'ine 2 veriyor). Bu yüzden karşılaştırmalar aynı hakemle yapıldı ve kapı tabanı olarak hakemin v1 cevaplarına verdiği puan (3B 91, 8B 97) alındı. `puan_elle` sütunu doldurulursa `report` elle puanı kullanır.

## Sonuçlar

| Yapılandırma | Puan /114 | Yok doğru | Yanlış "yok" | Atıflı | İlk token medyan | Kapı |
|---|---|---|---|---|---|---|
| 3B · `rag_chat@v1` · dense | **90** | **6/6** | 4/57 | – | 469 ms | ✔ (91 ± 2) |
| 3B · `rag_chat@v1` · hibrit | 86 | 5/6 | 6/57 | – | 453 ms | ✘ Q3, Q5, Q6 |
| 3B · `rag_chat@v2a` · hibrit | 103 | 2/6 | 0/57 | – | 494 ms | ✘ Q6 |
| 3B · `rag_chat@v2b` · hibrit | **106** | 2/6 | 0/57 | 57/57 | 503 ms | ✘ Q6 |
| 3B · `rag_chat@v2c` · hibrit | 105 | 2/6 | 0/57 | 57/57 | 494 ms | ✘ Q6 |
| 3B · `rag_chat@v2d` · hibrit | 99 | 4/6 | 2/57 | 55/55 | 501 ms | ✘ Q6 |
| 3B · `rag_chat@v2d` · dense | 98 | 5/6 | 1/57 | 55/56 | 487 ms | ✘ Q6 |
| 8B · `rag_chat@v1` · hibrit | **99** | **6/6** | 4/57 | – | 946 ms | ✔ (≥ 97) |
| BİLGE 9B · `rag_base@v1` · hibrit | 70 | 5/6 | 7/57 | 26/50 | 2.440 ms | Q10: raporlanır; durmayan cevap 0 |

## Kararlar (PLAN K-20)
1. **Varsayılan istem `rag_chat@v1` kalır.** v2 istemleri cevaplanabilir sorularda çok daha iyi (+17…+20 puan, yanlış "yok" 0), ama gerçekte olmayan bilgide **uyduruyor**: "GPT-4 175 milyar parametre", "Chroma Python'da yazılmıştır". Q6 (6/6) kapısı bu yüzden var.
2. **Varsayılan arama dense'e döner (K-18 geri alındı).** Hibrit arama Recall@4'ü artırıyordu (F2.5), ama aynı istemle 3B'nin cevap puanı 90 → 86'ya düştü ve bir "yok" sorusunda uydurdu. Kanıt iki durumda da kaynaklardaydı; değişen, parçaların sırası ve içeriği. Arama ölçütü tek başına yeterli değil.
3. **Neden v2a/b/c uyduruyor?** Kurallar sistem mesajında. v2d'de aynı kurallar v1'deki gibi kullanıcı mesajına, kaynakların hemen üstüne taşındı ve gerçek "yok" 2/6'dan 4–5/6'ya çıktı. Tam çözüm değil; backlog B12.
4. **Q8:** 3B'de ilk token medyanı 0,45–0,50 sn (kapı ≤ 1,0, hedef ≤ 0,6 ✔). 8B 0,95 sn.
5. **BİLGE (Q10):** 70/114, sayı sorularında zayıf (9/26), 63 cevabın hepsi durdurma dizgisiyle kendiliğinden bitti. Atıf yarı yarıya (26/50). Deneysel etiketi yerinde.

Not: 8B hibrit aramayla ölçüldü; v1'de dense ile elle 97 almıştı, iki durumda da kapıyı geçiyor.
