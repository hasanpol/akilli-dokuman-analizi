# F8.5 · Q2 teşhisi: v1 kodu bugünkü ortamda

12 Aralık 2026, Claude.

## Soru

F2'de v2'nin dense araması v1 ile birebir aynıydı: R@1 0,72 (`v2_esdeger`). F8'de aynı v2 kodu ve aynı `index_version` (`76426b043e74`, 186 parça) R@1 0,70 verdi (`f8_dense`, `f8_dense_repeat`). Fark kodda mı, ortamda mı?

## Bulgu 1: Ollama ölçümler arasında güncellendi

`%LOCALAPPDATA%\Ollama\server*.log` kayıtları:

| Zaman | Ollama sürümü | Ölçüm |
|---|---|---|
| 11 Aralık 12:46 → 12 Aralık 06:55 | 0.40.21 | F2 (`v2_esdeger`, 02:40), F2.5 deneyleri, F3 |
| 12 Aralık 07:18 (`upgrade.log`) | 0.40.22 | F8 (`f8_dense`, 15:13) |

Ollama Windows'ta kendini otomatik güncelledi. Embedding modeli (`embeddinggemma:latest`, `85462619ee72`) değişmedi. `61c8609..1b51536` arasında dense arama yolunda (embedding, vektör deposu, `DenseRetriever`, ölçüm betiğinin dense dalı) davranış değişikliği yok.

## Bulgu 2: v1'in kendi kodu da bugün 0,70 veriyor

v1'in `Kod/olcum.py` fonksiyonları (`test_setini_oku`, `kutuphane_kur`, `arama_olc`, `recall_hesapla`) kök `.venv` ile, **bellekteki** Chroma'da, `Veri/` klasörüne hiçbir şey yazmadan çalıştırıldı. (F9.3'ten sonra v1 kodu depoda yok; yeniden denemek için `git worktree add ..\v1 v1-streamlit` ve v1 kurulumu gerekir.)

```python
import sys

sys.path.insert(0, "Kod")
import olcum

sorular = olcum.test_setini_oku()
db, n = olcum.kutuphane_kur(olcum.PARCA_BOYUTU, olcum.ORTUSME, olcum.EMBEDDING_MODELI)
olcum.arama_olc(db, sorular)
for k in olcum.K_DEGERLERI:
    print(k, olcum.recall_hesapla(sorular, k))
```

| Koşu | Kod | Ollama | R@1 | R@2 | R@4 | R@6 | R@8 |
|---|---|---|---|---|---|---|---|
| v1-Faz 5 (arşiv) | v1 | eski | 0,72 | 0,91 | 0,95 | – | – |
| `v2_esdeger` | v2 | 0.40.21 | 0,72 | 0,91 | 0,95 | 0,96 | 0,98 |
| `f8_dense` | v2 | 0.40.22 | 0,70 | 0,89 | 0,95 | 0,96 | 0,98 |
| **`f8_v1_kod_ayni_ortam`** | **v1** | **0.40.22** | **0,70** | **0,89** | **0,95** | **0,96** | **0,98** |

186 parça, 57 ölçülen soru, 11,6 sn. Soru soru karşılaştırma: v1'in kanıt sıraları `f8_dense.csv` içindeki `kanit_sirasi` sütunuyla **57/57 aynı** (fark 0).

## Sonuç

v2, aynı ortamda v1 ile birebir aynı sıralamayı üretiyor; v1'in gerisinde değil. 0,72 değeri Ollama 0.40.21 ortamına bağlı bir ölçümdü. Q2 kapısı, PLAN §1'deki "v2 hiçbir ölçütte v1'in gerisine düşemez" ilkesine göre aynı ortamda yeniden ölçülen v1 ile karşılaştırılır (PLAN K-24). Q2 hedefi (0,80) ise iki ortamda da tutturulamadı.

CPU teşhis koşusu (`f8_dense_cpu`, R@1 0,72) yürütme donanımının da sayıları oynattığını gösterir. Bu, aynı ortamdaki v1/v2 karşılaştırmasını değiştirmez. Varsayılan GPU kalır, çünkü üretim ve Q9 bu ayarla ölçüldü.

Önlem: demo bilgisayarında Ollama otomatik güncellemesi demo öncesinde kapatılır ve sürüm `ollama --version` ile kaydedilir (PLAN R14).
