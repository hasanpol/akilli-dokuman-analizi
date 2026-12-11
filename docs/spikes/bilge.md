# Spike: BİLGE 9B Base (F0.6, 12 Aralık 2026)

**Soru:** BİLGE 9B (IQ4_XS) RTX 4050'nin 6 GB VRAM'inde, embedding modeliyle birlikte, RAG istemiyle kullanılabilir hızda ve kontrollü (duran) cevap üretiyor mu? Hangi ayarlarla?

**Kısa cevap:** Evet. Tam GPU'da ~32,5 token/sn, 5,9 sn'de hazır. Base model olduğu için istem biçimi kritik: doğru few-shot şablonu ve durdurma dizgileriyle cevaplar 0,7–2,4 sn'de kendiliğinden duruyor. Yanlış şablonla 8 sorunun 6'sında 256 token boyunca kaynak uydurdu.

## Ortam
| | |
|---|---|
| Model | `C:\AI\Bilge-9B\yimila-Bilge-9B-Base-IQ4_XS.gguf` (5,0 GB, `qwen3` mimarisi, 36 katman, tokenizer `bilge`, `chat_template` yok) |
| Sunucu | `C:\AI\llama-bilge\build\bin\Release\llama-server.exe`, build 13191 (commit `eed15e543`), MSVC, CUDA 13.5 |
| GPU | RTX 4050 Laptop, 6.141 MiB; boşken 237–323 MiB dolu (masaüstü) |

## Bulgu 1: CUDA DLL'leri PATH'ten bulunmalı
İlk deneme çıkış kodu `0xC0000135` (DLL bulunamadı) ile çöktü. CUDA 13.5 sistem PATH'inde (`…\CUDA\v13.5\bin`, `…\bin\x64`) var, ama CUDA kurulmadan önce açılmış süreçler (VS Code, terminaller) eski PATH'i görüyor.
**Karar (F3.2):** `llm/process.py`, llama-server'ı başlatırken ortamın PATH'ine CUDA `bin` ve `bin\x64` klasörlerini açıkça ekler (Machine `CUDA_PATH`'ten ya da `.env` → `CUDA_BIN_DIR`). Devralınan PATH'e güvenilmez.

## Bulgu 2: Bellek ve hız (yapılandırma A, tam GPU)
Komut: `llama-server -m <gguf> --host 127.0.0.1 --port 8081 -c 4096 -np 1 -ngl 99 -fa on --no-webui`

| Ölçüm | Değer |
|---|---|
| `/health` hazır olana kadar | **5,9 sn** |
| VRAM (toplam / BİLGE payı) | 5.576 MiB / ~5.250 MiB; boş ~565 MiB |
| Üretim hızı | **31,0–33,1 t/s** (ort. ~32,5). Kullanıcının daha önceki `llama-cli` ölçümü 20,1 t/s idi; fark büyük ihtimalle flash-attention ve tam GPU'dan |
| İstem işleme (prefill) | ~600 token → ~315 ms; ~800 token → ~400 ms (ilk istekte +200 ms ısınma) |

KV önbelleği f16'yla sığdığı için `-ctk/-ctv q8_0` gerekmedi. Bağlam 8192'ye çıkarılmak istenirse (F2/F3 kararı) önce q8 KV denenmeli. `-np 1` şart: tek kullanıcı var, her slot ayrı KV belleği ister.

## Bulgu 3: Embedding modeli birlikte (V4 kararı)
BİLGE yüklüyken `embeddinggemma` (Ollama):

| Mod | İlk çağrı (yükleme dahil) | Tek sorgu (sıcak) | 32 parçalık paket |
|---|---|---|---|
| Varsayılan (Ollama GPU'ya koydu, 686 MB) | 7,89 sn | **28 ms** | **0,40 sn** |
| `num_gpu: 0` (CPU) | 1,68 sn | 41 ms | 3,85 sn |

- Ollama, ~565 MiB boşluğa rağmen modeli tamamen "VRAM"e koydu; VRAM yalnızca +244 MiB arttı. Windows (WDDM) GPU belleğini sessizce paylaşımlı sistem belleğine taşırabiliyor.
- Sonrasında BİLGE yeniden ölçüldü: hız **değişmedi** (31,0–32,9 t/s), sunucu sağlıklı.
- **Karar (V4):** Varsayılan modda embedding GPU'da kalır. `.env` → `EMBED_NUM_GPU=0` ile CPU'ya alınabilir. Sorgu embedding'inde fark önemsiz (28 ↔ 41 ms); doküman işlemede 10 kat fark var (112 sayfa: GPU ~8 sn, CPU ~80 sn tahmini).
- **F3.3'te test edilecek:** BİLGE cevap üretirken aynı anda doküman işleme (eşzamanlı yük). Bu spike'ta çağrılar sıralıydı.

## Bulgu 4: İstem biçimi (en önemli bulgu)
8 soru (63'lük setten #5, #20, #30, #12, #50, #58 ve "yok" #37, #60), her soruya v1'deki gibi 4 kaynak parça (cevabı içeren parça + 3 dikkat dağıtıcı). `temperature 0.1, top_p 0.9, repeat_penalty 1.1, n_predict 256`.

| | Şablon A (PLAN §5.2 ilk taslağı) | Şablon B (düzeltilmiş) |
|---|---|---|
| Örnekler | 2 örnek (1 olumlu + 1 "yok"), örnek başına 1 kaynak | 3 örnek ("yok" önce, 2 olumlu sonra), örnek başına 3 kaynak, cevap 1. kaynakta değil |
| Durdurma | `["###", "\n\n\n"]` | `["\n\n", "\n[", "###"]` |
| Kendiliğinden duran | **2/8** (6'sı 256 token sınırına kadar `[5] isg_kanunu…` diye kaynak uydurdu) | **8/8** |
| Cevap süresi | 2,5–8,5 sn | **0,7–2,4 sn** |
| Cevaplanabilir 6 soru | 2 doğru, 4 yanlış "yok" | 3 doğru (#5, #12, #50), 1 kısmen (#20), 2 yanlış (#30 sayı, #58 çoklu) |
| "Yok" soruları | 2/2 | 2/2 (biri farklı cümleyle: "…cevaplanmamıştır") |

**Kararlar (F3.4 / F3.5):**
- `rag_base@v1` = **Şablon B** (bu belgedeki ve `rag_base` şablon dosyasındaki metin). Örnek dengesi ve örnek başına kaynak sayısı, gerçek istemle aynı yapıda olmalı.
- Durdurma dizgileri `["\n\n", "\n[", "###"]`, `n_predict` 160 yeterli. #30'da cevap tek `\n` sonrası "Bu bilgi dokümanda yok." ile çelişti; F3.7'de `"\n"` durdurması ayrıca denenecek.
- "Yok" tespiti tam cümleye değil kalıplara bakmalı (`dokümanda yok`, `cevaplanmamış`, `kaynaklarda (bulunmuyor|yer almıyor)`…). Base model sabit cümleyi her zaman birebir yazmıyor.
- Ölçümlerde `temperature 0` + sabit `seed`: 0,1'de iki çalıştırma arasında #20 ve #30'un cevapları değişti.
- Küçük örnek (8 soru) yalnızca yön gösterir. Asıl karşılaştırma F3.7'de 63 soruyla yapılacak.

## Lisans: `bilge-community-1.0` (BİLGEM Bilge Community License 1.0)
Kaynak: GGUF deposu `huggingface.co/Yimila/yimila-Bilge-9B-Base-GGUF` (resmî olmayan quant, TÜBİTAK'la bağlantısız), asıl model `huggingface.co/BILGEM-AI/Bilge-9B-base` (erişim için lisans kabulü gerekiyor).
- Kullanım amacı kısıtlı değil: ücretsiz, süresiz, dünya çapında lisans. Akademik ve yerel kullanım serbest.
- Atıf yükümlülüğü dağıtımda ya da **herkese açık** bir ürün/hizmette doğar: "Built with Bilge" (Türkçe "Bilge ile geliştirilmiştir") + `https://bilge.gov.tr/license` bağlantısı. Yerel kullanımda zorunlu değil.
- TÜBİTAK'ın çalışmayı onayladığı, test ettiği ya da doğruladığı ima edilemez. Model çıktıları TÜBİTAK görüşü gibi sunulamaz.
- Benchmark sonuçlarını yayımlamayı kısıtlayan madde bulunmadı.
- **Proje kararları:** (1) Rapor ve sunumda modelin kaynağı ve atfı verilir (aşağıdaki BibTeX). (2) Arayüzde model seçicide BİLGE'nin yanında "Bilge ile geliştirilmiştir" notu ve lisans bağlantısı gösterilir (zorunlu değil ama ucuz ve doğru; F6.4). (3) "Resmî olmayan GGUF sürümü kullanıldı" raporda belirtilir.

```bibtex
@misc{bilge2026,
  title     = {Bilge: A Family of Turkish-First Large Language Models},
  author    = {{TÜBİTAK BİLGEM Bilge Team}},
  year      = {2026},
  publisher = {TÜBİTAK BİLGEM}
}
```

## Seçilen sunucu yapılandırması (F3.2 bunu kullanır)
```
llama-server.exe -m %BILGE_MODEL_PATH% --host 127.0.0.1 --port 8081 -c 4096 -np 1 -ngl 99 -fa on --no-webui
ortam: PATH = <CUDA bin>;<CUDA bin\x64>;%PATH%
hazırlık: GET /health → 200 (~6 sn)
istek:   POST /completion {prompt, n_predict:160, temperature:0, seed:<sabit>, top_p:0.9,
                           repeat_penalty:1.1, stop:["\n\n","\n[","###"], cache_prompt:true}
```

Ham sonuçlar oturum scratchpad'inde kaldı (`bilge_A.jsonl`, `bilge_B.jsonl`, `bilge_B2.jsonl`); sayıların tamamı bu belgede.
