# eval/

Değerlendirme (ölçüm) altyapısı. Kural: **önce ölç**. Arama ya da istem değişikliği kalite kapısını geçmeden varsayılan olmaz ([PLAN §5.4](../docs/PLAN.md)).

| Klasör | Ne var | Faz |
|---|---|---|
| `datasets/` | Test setleri (18'lik, 63'lük, devam seti), test PDF'leri, uç durum PDF'leri | F2.1 |
| `runners/` | `retrieval.py` (Recall@k, MRR), `generation.py` (cevap kalitesi), `followup.py` | F2–F3 |
| `results/` | `experiments.csv` (deney özeti), `runs/` (soru soru sonuçlar), `v1/` (v1 ölçümleri, karşılaştırma için) | F2+ |

Betikler `backend/app` paketini doğrudan içe aktarır. Böylece ölçülen şey, kullanıcının kullandığı hattın kendisidir (v1'deki A5 sorunu).
