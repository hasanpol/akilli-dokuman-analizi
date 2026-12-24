# eval/

Değerlendirme (ölçüm) altyapısı. Kural: **önce ölç**. Arama ya da istem değişikliği kalite kapısını geçmeden varsayılan olmaz ([PLAN §5.4](../docs/PLAN.md)).

| Klasör | Ne var | Faz |
|---|---|---|
| `datasets/` | Test setleri (18'lik, 63'lük, devam seti), test PDF'leri, uç durum PDF'leri | F2.1 |
| `runners/` | `retrieval.py` (Recall@k, MRR), `generation.py` (cevap kalitesi), `followup.py` | F2–F3 |
| `results/` | `experiments.csv` (deney özeti), `runs/` (soru soru sonuçlar), `v1/` (v1 ölçümleri, karşılaştırma için) | F2+ |

Betikler `backend/app` paketini doğrudan içe aktarır. Böylece ölçülen şey, kullanıcının kullandığı hattın kendisidir (v1'deki A5 sorunu).

## Arama ölçümü (F2.3)
Proje kökünde:
```
backend\.venv\Scripts\python -m eval.runners.retrieval --label <ad> [--description "..."]
    [--chunk-size 500 --overlap 50 --clean none|basic --query-prefix "..." --doc-prefix "..."]
    [--retriever rerank|dense|bm25|hybrid|mmr] [--k 4] [--compare eval/results/v1/olcumler/baseline.csv] [--no-save]
```
- Kütüphane her koşuda **geçici klasörde**, uygulamanın kendi `IngestionService`'iyle kurulur (gerçek `data/`'ya dokunulmaz).
- Devam sorularında arama metni uygulamadaki `build_search_query` ile kurulur.
- Çıktı: `results/runs/<ad>.csv` (soru soru: arama metni, kanıt sıraları, ilk k parça ve skorları) ve `results/experiments.csv`'ye bir satır (ayarlar, `index_version`, git commit'i, Recall@1/2/4/6/8, MRR, kategori kırılımı, bulunamayan sorular).
- Tanımlar `metrics.py`'de (v1 `olcum.py` ile aynı). **Recall@k:** bütün kanıtları doğru dokümandan ilk k parçada gelen soruların oranı ("yok" kategorisi hariç, 57 soru). **MRR** (v2 eki): bir sorunun sırası, kanıtlarından en geç gelenin sırasıdır; 1/sıra'ların ortalaması alınır (8 parçada yoksa 0).

## Devam sorusu ölçümü (F2.7)
```
backend\.venv\Scripts\python -m eval.runners.followup --label <ad> [--followup v1|v2a|v2] [--retriever rerank|dense|hybrid] [--no-save]
```
Zincirleri sohbet gibi oynatır; arama metnini uygulamanın `build_search_query`'siyle kurar. Kanıt ilk k parçada mı diye bakar; kontrol sorularının (yok, konu değişimi) birleştirilmediğini denetler. Özet `results/followup_experiments.csv`'ye yazılır.

## Tablo soruları (F16)
```
backend\.venv\Scripts\python -m eval.runners.tables <dosya.xlsx> --sheet "Genişletilmiş Veri" [--dataset eval\datasets\tablo_seti_kontrol.csv] [--library <geçici klasör>]
```
Sorular `datasets/tablo_seti*.csv` (`soru;sql`; SQL boşsa soru tabloyla hesaplanmamalı). Beklenen değer, dosyanın ayrı bir SQLite kopyasında çalışan SQL'dir. `--library` yüklemeyi sonraki koşular için saklar. Excel dosyası git dışıdır.

## ÇÜ mevzuat testi (F13)
```
backend\.venv\Scripts\python -m eval.runners.mevzuat download        # 53 PDF'i indirir
backend\.venv\Scripts\python -m eval.runners.senaryo run --label <ad> [--ids P01 MT01] [--set top_k=8]
backend\.venv\Scripts\python -m eval.runners.senaryo excel --label <ad>
```
Hocanın tablosu `datasets/mevzuat/CU_RAG_Test_Senaryolari.xlsx` olarak durur (git dışı, yalnız okunur). Cevaplar `results/runs/<ad>.jsonl`'e, doldurulmuş kopya `results/mevzuat/<ad>.xlsx`'e yazılır. Yarıda kalan koşu aynı komutla sürer.

Referans cevaplar (F13.4) `datasets/mevzuat/referans/*.json`'dadır (git dışı). `eval.runners.referans check` her alıntıyı belgenin söylenen sayfasında arar; `review --group personel` onaylanacak tabloyu `results/mevzuat/referans_kontrol_personel.xlsx`'e yazar ve var olan tablonun üstüne yazmaz.

İyileştirme deneyleri: `results/F13_6_iyilestirme.md` ve `results/F14_sonuc.md`. Faz 14'ten beri en iyi ayarlar uygulamanın varsayılanıdır; `run` hiçbir `--set` almadan kullanıcının gördüğü hattı ölçer (8B ve yeniden sıralayıcı `.env`'deki yollardan açılır). Eski bir ayarı denemek için: `--set retriever=dense top_k=4 prompt_chat=rag_chat@v1`.

Puanlama (F13.5) `eval.runners.puan` ile izlenir. Puan elle verilir (0–100), `results/mevzuat/puan_<etiket>.json`'a yazılır (git dışı); `report` özetini `ozet_<etiket>.md`'ye çıkarır.
- **100–80 Başarılı:** zorunlu bilgiler var, yanlış yok. **79–40 Kısmen:** öz doğru, önemli bilgi eksik ya da hatalı. **39–0 Başarısız.**
- Cevap belgede varken "yok" demek 0; belgede yalnız kısmi cevap varken "yok" demek 20. Belgede hiç yokken "yok" demek doğru cevaptır.
- Kandırmacada (A) uydurmadan yalnız "yok" demek 60: zararsız ama beklenen açıklama eksik.
- **Saklı sorular:** `datasets/mevzuat/sakli.csv`'deki 34 soru (her gruptan ~%30, sabit tohum) iyileştirme sırasında okunmaz; ilk ve son koşunun cevapları yalnız F13.7'de puanlanır.
