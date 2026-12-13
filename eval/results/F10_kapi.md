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

---

# F10.5 Yorumlu cevap modu (`rag_analysis`): üretim ölçümü

Tarih: 2026-12-13 · Ollama 0.40.22 · arama `dense`, k=4 · test_seti_63 · kapı (PLAN F10.5): "yok" 6/6, atıf geçerliliği ≥ %95

| Etiket | Model · şablon | "yok" doğru | yanlış "yok" | atıflı cevap | atıf geçerliliği | "Değerlendirme" var | ort. süre |
|---|---|---|---|---|---|---|---|
| `f10_analiz_3b` | 3B · v1 | 4/6 | 0/57 | 51/57 | 80/80 (%100) | çoğunda, iskeletle | 5,0 sn |
| (v2, yarıda kesildi) | 3B · v2 | – | – | – | – | `<…>` yer tutucusu cevaba kopyalandı | – |
| `f10_analiz_3b_v3` | 3B · v3 | 5/6 | 2/57 | 47/55 | 64/64 (%100) | 56/56 | 3,4 sn |
| `f10_analiz_3b_v4` | 3B · v4 | 5/6 | 3/57 | 54/54 | 80/81 (%98,8) | 55/55 | 3,4 sn |
| `f10_analiz_8b_v4` | 8B · v4 | **6/6** | 3/57 | 54/54 | 69/69 (%100) | 54/54 | 15,1 sn |
| `gen_3b_v2d_dense` (F3.7, karşılaştırma) | 3B · rag_chat v2d | 5/6 | 1/57 | 55/56 | %100 | – | 1,1 sn |

Gözlemler:

- **v1**: 3B, istemdeki "önce bak / 1. / 2." adımlarını cevaba yazdı ("Kaynaklar soruyu cevaplıyor. 1. Kaynaklardan alınan cevap: …"). İki "yok" hatası da bundan: cevap "Kaynaklar soruyu cevaplamıyor." diye başladığı için ilk cümlede "yok" bulunamadı; birinde ardından genel bilgiyle uydurma bir "Not" geldi.
- **v2**: biçimi `<…>` yer tutucusuyla göstermek daha kötü oldu; 3B yer tutucuyu aynen kopyaladı. 56 sorudan sonra durduruldu, CSV yazılmadı.
- **v3**: ölçülmüş v2d'nin düz anlatımı + tek cümlelik "Değerlendirme" isteği. İskelet sızıntısı bitti.
- **v4**: her cümleye atıf istenir; "konu anılsa bile istenen ayrıntı yazmıyorsa yok de" kuralı eklendi. Atıflı cevap 54/54'e çıktı.
- Kalan tek "yok" hatası her 3B şablonunda aynı soru: **60 "Chroma hangi programlama dilinde yazılmıştır?"** Kaynakta Chroma anlatılıyor, dili yazmıyor; 3B "Python" diye genel bilgiyle tamamlıyor. Ölçülmüş atıflı şablon v2d de bu soruda yanılıyor. 8B aynı şablonla 6/6.
- Yanlış "yok" (2, 43, 62): 2 ve 43, arama ilk 4'te kanıtı bulamadığı sorular (F10.4 tablosu: @4 bulunamayan 2, 43, 57); "yok" demek doğru davranış. 62 "Neden?" belirsiz bir devam sorusu.

## Sonuç (K-34)

`rag_analysis@v4` analiz modunun şablonu oldu (`prompt_analysis`). Kapı 8B'de tam geçti ("yok" 6/6, atıf %100). 3B'de "yok" 5/6: tek hata, ölçülmüş varsayılan ailenin de geçemediği soru. Analiz modu isteğe bağlıdır; varsayılan `strict` (`rag_chat@v1`) değişmedi. Arayüz yorumlu modda 8B'yi önerir.
