# Faz 11: Hız ve doğruluk

Faz 10'un sonunda uygulama her biçimi okuyabiliyordu, ama kullanıcının en büyük şikâyeti yavaşlıktı:

- uygulama açılınca ilk soru ~9 sn bekliyordu;
- 112 sayfalık bir PDF'i işlemek 16 sn, analizini yazmak 5 dakika sürüyordu;
- yükleme bittiği hâlde arayüz "Hazır" yazısını 1–3 sn geç gösteriyordu.

Bu fazda önce **ölçtük**, sonra yalnız ölçümün gösterdiği darboğazları değiştirdik. Her değişiklik ya hız tablosundaki bir hedefe (H1–H8, PLAN §8 Faz 11) ya da doğruluk kapısına (§5.4) bağlı. Bütün sayılar `eval/results/F11_hiz.md` ve `eval/results/F11_dogruluk.md` dosyalarında.

## 1. Önce ölçmek: `eval/runners/speed.py` (F11.1)

Bir şeyi hızlandırmadan önce zamanın nereye gittiğini bilmek gerekir. `speed.py` dört bölümü ayrı ayrı ölçer:

- **ingest:** bir dosyanın okunma, parçalanma ve embedding süresi, adım adım;
- **embed:** embedding'in paket boyu (16, 32, 64, 128) ve eşzamanlı istek sayısıyla nasıl değiştiği;
- **chat / app:** gerçek uygulamayı ayrı bir portta açıp ilk token'ın ne zaman geldiği;
- **analysis:** doküman analizinin süresi.

Her ölçüm geçici bir veri klasörüyle (`ADA_DATA_DIR`) çalışır; gerçek kütüphaneye dokunmaz. Sonuç `eval/results/speed/<ad>.json` dosyasına yazılır.

İlk ölçümün dersleri:

- Embedding paket boyunu ya da eşzamanlılığını değiştirmek hızı **etkilemiyor**: Ollama paketleri zaten sırayla işliyor.
- Aynı modeli llama.cpp ile çalıştırmak 5 kat hızlı, ama vektörler farklı çıkıyor ve arama kalitesi düşüyor. Bu yüzden embedding Ollama'da kaldı (K-36). llama.cpp yolu kodda seçenek olarak duruyor.
- Açılıştaki 9 saniyenin neredeyse tamamı **modelin belleğe yüklenmesi**.

## 2. Isınma ve bellekte tutma (F11.2)

`ModelManager.warm_up()` (`backend/app/llm/manager.py`), uygulama açılınca arka planda varsayılan sohbet modeline tek bir token ürettirir. Model belleğe yüklenir ve kullanıcı ilk sorusunu sorduğunda hazır bekler. Embedding modeli de aynı anda ısıtılır.

İki ayrıntı önemli:

1. Isınma, sohbetle **aynı `num_ctx`** ile yapılır. Ollama'da bağlam boyu farklı bir istek modeli yeniden yükletir; ısınmanın faydası kaybolurdu.
2. Embedding modeli için `keep_alive="30m"` gönderilir. Ollama'nın varsayılanı 5 dakikadır; 5 dakika boşta kalınca model bellekten atılıyor ve sonraki soru ~5 sn bekliyordu.

Isınma sürerken modeller ekranı "Isınıyor…" gösterir. BİLGE ısıtılmaz: 5 GB VRAM'i kullanıcı istemeden almamalı.

Sonuç: açılıştan sonra ilk token 9,1 → **0,69 sn** (H6).

## 3. Yükleme hattı (F11.3)

**Tekrar eden parça bir kez gömülür.** Uzun dokümanlarda aynı metin defalarca geçer: sayfa başlıkları, alt bilgiler, kopyalanmış bölümler. `_embed_and_store()` (`services/ingestion.py`) önce metinleri bir sözlükte toplar:

```python
unique: dict[str, int] = {}
for chunk in chunks:
    unique.setdefault(chunk.text, len(unique))
```

`setdefault` bir metni ilk gördüğünde ona bir sıra numarası verir, sonra gördüğünde dokunmaz. Yalnız benzersiz metinler gömülür; her parça vektörünü kendi metninin sıra numarasından alır. Aynı metin her zaman aynı vektörü verdiği için sonuç birebir aynı, yalnız daha hızlı. 112 sayfalık test dosyası 16,2 → **3,9 sn** (H1). Dürüst not: o dosya İSG kanununun dört kopyası; tekrarsız 112 sayfa hâlâ ~14 sn sürer.

**Paralel OCR.** Taranmış sayfalar `ocr.py` içindeki bir süreç havuzunda (çekirdek sayısının yarısı, en çok 4) aynı anda okunur. Havuz uygulama açılınca ısıtılır; soğuk havuzun açılması 2,3 sn sürüyor ve kazancı yiyordu. 4 sayfa tarama 4,2 → **1,86 sn** (H3).

**Anlık iş durumu.** Arayüz eskiden işleri 1–3 sn aralıkla soruyordu. `useJobs()` kancası artık yalnız süren bir iş varken 400 ms aralıkla sorar, iş yokken hiç sormaz (K-37). Word dosyasını bırakmaktan "Hazır" yazısına **2,31 sn** (H2).

## 4. Analiz hızı (F11.4)

Analiz, dokümanı modelin bağlamına sığan bölümlere ayırır, her bölümden not çıkarır, notlardan rapor yazar. Süreyi belirleyen şey bölüm sayısı. İki değişiklik yapıldı:

1. **Bağlam 4096 → 8192 token (K-38).** Bölümler iki kat büyüdü, sayıları yarıya indi (112 sayfa: 40 → 17 bölüm). Sohbet de aynı bağlamla çalıştığı için 63 soruluk set yeniden ölçüldü: puanlar aynı, 3B'nin 63 cevabının 63'ü harfi harfine aynı.
2. **Kısa not şablonu `doc_notes@v2`.** Her bölümden en çok 6 madde, madde başına en çok 20 kelime. Notlar kısa olunca rapor istemine daha çok bölüm sığıyor ve yoğunlaştırma turu gerekmiyor.

Kaliteyi ölçmek için `eval/runners/analysis_quality.py` yazıldı. Raporu üç açıdan puanlar: atıflar var olan sayfayı mı gösteriyor, atıflı cümlenin kelimeleri o sayfada geçiyor mu, dokümanın kaç bölümü raporda temsil ediliyor. Ayrıca 8B hakem iki raporu karşılaştırır.

Sonuç: 112 sayfa 298 → **122 sn** (H4), atıfların hepsi geçerli, kapsam 0,225 → 0,425.

## 5. Önden analiz (F11.5)

En hızlı analiz, kullanıcının hiç beklemediği analizdir. `services/prefetch.py` içindeki `AnalysisPrefetcher`, yükleme biter bitmez 30 sayfaya kadar olan dokümanları sıraya koyar ve arka planda analiz eder.

Asıl zorluk, bunun sohbeti yavaşlatmaması. GPU aynı anda tek bir model üretimi yapabilir. Çözüm bir "kullanıcı işi" sayacı:

```python
with services.prefetch.interactive():
    yield from services.chat.ask(request, cancel)
```

`with` bloğuna girilince sayaç artar ve süren önden analizin akışı iptal edilir. Blok bitince sayaç azalır; 3 sn sessizlik olunca önden analiz kaldığı yerden sürer. "Kaldığı yerden" mümkün, çünkü `AnalysisService` biten bölümlerin notlarını bellekte tutar: anahtar (doküman, model, şablon, bölüm metni).

Ölçüm: analiz sürerken sorulan sorunun ilk token'ı 0,70 sn, analiz yokken 0,73 sn; yani soru hiç beklemiyor. 28 sayfalık doküman yüklendikten 58 sn sonra analizi kendiliğinden hazır (H5).

API, her dokümanın analiz durumunu `analysis_state` alanıyla bildirir: `none`, `queued`, `running`, `ready`. Arayüz bunu doküman kartında "Analiz hazır" ya da "hazırlanıyor…" rozeti olarak gösterir (Faz 12).

## 6. Yeni bir ölçüm seti: Word, PowerPoint, Excel, tarama (F11.6)

63 soruluk set yalnız iki PDF'ten geliyordu. Faz 10'da eklenen biçimlerin doğruluğunu ölçmek için `eval/runners/multiformat.py` yazıldı:

- `build` dört **kurgusal** doküman üretir: bir Word yönetmeliği, 7 slaytlık bir sunum, iki sayfalı bir Excel raporu ve metin katmanı olmayan bir taranmış PDF. Kurgusal olmaları önemli: modelin bu bilgileri önceden "bilmesi" imkânsız, cevap ancak dokümandan gelebilir.
- `check` dokümanları uygulamanın kendi okuma hattından geçirir ve her sorunun kanıt cümlesinin okunan metinde birebir geçtiğini denetler. Taranmış PDF'te kanıt OCR'ın çıktısıyla eşleşmek zorunda.

Sorular `eval/datasets/test_seti_cok_bicim.csv` dosyasında (35 soru, 4'ü "yok" sorusu). Bütün ölçüm betiklerine `--set cok_bicim` seçeneği eklendi: aynı betik hangi soru setiyle ve hangi dokümanlarla çalışacağını `eval/common.py` içindeki `QA_SETS` sözlüğünden okur.

Sonuç: 3B 59/62, 8B 62/62. Excel'in 18 sayı sorusunun hepsi doğru. Bu, Faz 10'daki "her satırı sütun adlarıyla yaz" kararının işe yaradığını gösteriyor.

## 7. Doğruluk deneyleri ve "kapı" (F11.7)

Projenin bir kuralı var: arama ya da istem değişikliği, ancak **değerlendirme kapısından** geçerse varsayılan olur. Recall@4 en çok 0,01 düşebilir, 3B puanı düşmez, "yok" soruları 6/6 kalır. Faz 11'de buna bir şart daha eklendi: hız hedefleri bozulmaz.

Dört fikir denendi; her biri tek değişken, öncesi ve sonrası aynı sorularla:

1. **Komşu parça** (`rag/retrieval/neighbors.py`): bulunan parçanın aynı sayfadaki öncesi ve sonrası da modele verilir. Bu bir "sarmalayıcı": asıl aramayı (`inner`) çağırır, sonucunu alır, yalnız parçaların metnini uzatır. `merge_overlap()` iki parçanın örtüşen kısmını bir kez yazar. Puan biraz arttı, ama model uzun metinde yavaşladı (ilk kelime 0,46 → 0,80 sn) ve devam sorularında karıştı. Kapı geçilmedi; özellik `ADA_CONTEXT_NEIGHBORS` ayarıyla kapalı duruyor.
2. **Yapı farkındalıklı parçalama, 700/70:** çok biçimli sette tam puan, ama 63'lük sette 4 puan kayıp.
3. **Başka embedding modelleri** (`bge-m3`, `qwen3-embedding`): biri aramada kapıyı geçemedi, öteki "yok" sorularından birini kaçırdı.
4. **Yeniden sıralayıcı:** hiç yapılmadı. Sıcak ilk kelimeye kalan süre payı (~140 ms), böyle bir modelin çalışma süresinden kısa.

Bu bir başarısızlık değil, kapının işini yapması: dört değişikliğin her biri bir yerde iyi görünüyordu ama bir başka yerde bir şeyi bozuyordu. Hepsi ölçüldü, kaydedildi (PLAN K-40) ve varsayılanlar değişmedi.

## 8. Bu fazdan öğrendiklerimiz

- **Önce ölç.** Embedding'i paralelleştirmek "kesin hızlandırır" gibi görünüyordu; ölçünce hiç etkisi olmadığı çıktı. Zaman model yüklemede ve tekrar eden işteydi.
- **Kullanıcının beklediği süre, işin süresi değildir.** Önden analiz, analizi hızlandırmadı; kullanıcının onu beklemesini ortadan kaldırdı.
- **Hız ve doğruluk birlikte ölçülür.** Bağlamı büyütmek analizi hızlandırdı. Ama sohbet de o bağlamla çalıştığı için önce 63 soruyla kapıdan geçirildi.
