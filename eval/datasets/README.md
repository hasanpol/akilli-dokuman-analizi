# eval/datasets/

v1'den **kopyalanan** değerlendirme verileri (F2.1). Asılları `Veri/` altında; o klasör F9'a kadar v1 uygulaması için yerinde duruyor. Testler ve ölçümler artık buradaki kopyaları kullanır.

| Dosya | v1'deki adı | İçerik |
|---|---|---|
| `test_seti_63.csv` | `Veri/test_seti_v2.csv` | 63 soru, 2 doküman. Kategoriler: basit 30, sayı 13, çoklu 7, devam 7, yok 6. Arama ölçümü (Recall@k) "yok" dışındaki **57 soru** üzerinden yapılır |
| `test_seti_18.csv` | `Veri/test_seti.csv` | deneme.pdf üzerinde 18 soru (v1'in ilk regresyon seti) |
| `devam_seti.csv` | `Veri/devam_test_seti.csv` + F2.7 | 7 zincir: 10 devam sorusu + 2 kontrol (6.1 yok, 7.1 konu değişimi). Her zincirin `sira=0` satırı konuyu açar, puanlanmaz. **F2.7'de eklenen sütunlar:** `dokuman`, `kanit` (PDF metninde birebir doğrulandı) |
| `documents/` | `Veri/*.pdf` | `deneme.pdf` (4 sayfa, 18 parça), `isg_kanunu_6331.pdf` (28 sayfa, 168 parça) |
| `edge_cases/` | `Veri/uc_durumlar/` | `bozuk.pdf` (PDF değil), `sifreli.pdf` (parola 1234), `taranmis.pdf` (resim), `uzun_112_sayfa.pdf` (İSG × 4, 672 parça) |
| `mevzuat/` | – (F13) | Hocanın 116 senaryoluk testinin kaynakları: ÇÜ personel (16) ve öğrenci (37) mevzuatı. PDF'ler git dışı; `python -m eval.runners.mevzuat download` ile iner. `manifest.csv`: adres ve SHA-256; `okunabilirlik.csv`: sayfa, karakter, madde sayısı |

## Sütunlar (`test_seti_63.csv`)
`no;dokuman;kategori;onceki_sorular;soru;beklenen_cevap;kanit`. Ayırıcı `;`, kodlama UTF-8 BOM (Excel'de doğrudan açılır).
- `kanit`: cevabı içeren cümle(ler). Birden fazlaysa `|` ile ayrılır. Bir soru, **bütün** kanıtları doğru dokümandan ilk k parçada geldiyse "bulundu" sayılır.
- `onceki_sorular`: devam sorularında sohbette önceden sorulmuş sorular, ` / ` ile ayrılır.

**Sınırlılık:** Test setleri ekip tarafından, dokümanlar bilinerek yazıldı (PLAN §1).
