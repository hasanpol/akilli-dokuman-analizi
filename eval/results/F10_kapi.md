# F10.4 Kalite kapısı: çok biçimli okuma metinli PDF yolunu değiştirmedi

Tarih: 2026-12-13 · Ortam: Ollama 0.40.22 (F8 ile aynı, K-24) · commit `fff4032`

## Arama (Q1, Q2): `eval.runners.retrieval --label f10_pdf_yolu`

Kütüphane uygulamanın yükleme servisiyle kuruldu; F10.3'ten beri her dosya `formats.convert` üzerinden okunuyor.

| Ölçüt | F8 (`f8_dense_repeat`) | F10.4 (`f10_pdf_yolu`) |
|---|---|---|
| index_version | `76426b043e74` | `76426b043e74` |
| Parça sayısı | 186 | 186 |
| R@1 / R@2 / R@4 / R@6 / R@8 | 0,70 / 0,89 / 0,95 / 0,96 / 0,98 | 0,70 / 0,89 / 0,95 / 0,96 / 0,98 |
| MRR | 0,818 | 0,818 |
| @4 bulunamayan | 2, 43, 57 | 2, 43, 57 |

Soru soru kanıt sırası: **57 / 57 aynı** (`runs/f8_dense_repeat.csv` ↔ `runs/f10_pdf_yolu.csv`, `kanit_sirasi` sütunu).

## İşleme süresi (Q9): 112 sayfalık PDF, gerçek embedder, OCR açık

| | F8 | F10.4 |
|---|---|---|
| `ingest` toplam | 15,4 sn | 13,5 sn |
| Okuma + "taranmış mı" denetimi | – | 0,16 sn |
| OCR'lanan sayfa | – | 0 (metinli PDF) |

Kapı ≤ 25 sn: geçti. Fark ölçüm gürültüsü içinde; okuma adımının ek maliyeti 0,16 sn.

## OCR (bilgi)

Gerçek 4 sayfalık tarama (`edge_cases/taranmis.pdf`, ~100 dpi): `tessdata_fast`, 300 dpi'de 3,4 sn (sayfa başına ~0,85 sn), 944 doğal kelime. `tessdata_best` 11,0 sn / 946 kelime (K-31).

## Sonuç

Üretim ve istem değişmedi; üretim ölçümleri (Q3–Q8) aynı parçalar ve aynı istemle çalıştığı için yeniden koşulmadı. Kapı geçti.
