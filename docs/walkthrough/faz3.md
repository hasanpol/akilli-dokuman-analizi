# Faz 3 anlatımı: Dil modeli katmanı, 3 model ve istem sistemi

Bu fazda uygulama ilk kez **cevap veriyor**. Faz 1 PDF'leri parçalayıp kütüphaneye koydu, Faz 2 doğru parçaları bulmayı öğrendi; Faz 3 bulunan parçaları modele verip cevabı akış hâlinde alıyor, cevabı inceliyor ve her şeyi kaydediyor. Üç model aynı kapıdan geçiyor: Ministral 3B, Ministral 8B (Ollama) ve BİLGE 9B (llama.cpp). Fazın sonunda bütün istem sürümleri 63 soruluk setle ölçüldü.

## 1. Ortak arayüz: `app/llm/base.py`
v1'de model, arayüz dosyasının içinde doğrudan `ChatOllama(...)` diye çağrılıyordu. Üçüncü bir model (BİLGE) bu yapıya eklenemezdi. Şimdi her model sağlayıcısı aynı sözleşmeye uyuyor:
```python
class LLMProvider(Protocol):
    def stream(self, prompt, params, cancel=None) -> Iterator[TokenEvent | DoneEvent]: ...
```
- **İki tür istem var.** `ChatPrompt`, mesaj listesidir (sistem, kullanıcı, asistan); Ministral modelleri bunu anlar. `CompletionPrompt` ise tek parça düz metindir. BİLGE bir **Base** model, sohbet biçimini bilmiyor; ona metin verilir, model metni devam ettirir.
- **Akış (stream):** Cevap kelime kelime gelir (`TokenEvent`), en sonda bir kez `DoneEvent` gelir. `DoneEvent` ölçümleri taşır: istem kaç token, cevap kaç token, ilk token kaç milisaniyede geldi, neden durdu ("stop" ya da "length").
- **İptal:** `cancel` bir `threading.Event`. Kullanıcı "Durdur"a basınca olay kurulur, sağlayıcı bir sonraki parçada akışı keser.
- **`GenerationParams`:** sıcaklık (varsayılan 0, yani hep aynı cevap), en fazla token, durdurma dizgileri, `seed`.

## 2. Ollama sağlayıcısı: `app/llm/ollama_provider.py`
Ministral 3B ve 8B için. LangChain yerine `ollama` paketinin kendisi kullanılıyor; bir katman eksik, ne olduğu daha görünür.
- `num_ctx=4096`: modelin bir seferde görebildiği en fazla token (v1 ile aynı).
- `keep_alive="30m"`: model kullanılmasa da 30 dakika bellekte kalır, ikinci soru beklemez.
- Hatalar Türkçeye çevrilir: Ollama kapalıysa "Ollama çalışmıyor. Başlat menüsünden…", model indirilmemişse "ollama pull …" önerisi.

## 3. BİLGE: `app/llm/process.py` ve `app/llm/llamacpp_provider.py`
BİLGE'nin tokenizer'ını standart llama.cpp ve Ollama tanımıyor. Bu yüzden özel derlenmiş bir `llama-server.exe` gerekiyor. Uygulama bu sunucuyu kendisi açıp kapatıyor.
- **`LlamaServerProcess`:** Sunucuyu F0.6'da ölçülen ayarlarla başlatır (`-c 4096 -ngl 99 -fa on`), `/health` "hazır" diyene kadar bekler, işi bitince kapatır. Sunucunun çıktısı `data/logs/llama-server.log` dosyasına yazılır.
- **CUDA tuzağı:** Sunucu, Windows'un `0xC0000135` hatasıyla (DLL bulunamadı) hemen kapanıyordu. Sebebi, CUDA'nın `bin` klasörlerinin PATH'te olmamasıydı. Bu klasörler artık sırayla `.env`'den, `CUDA_PATH`'ten ve Windows kayıt defterinden bulunup sunucunun ortamına ekleniyor. Bu hata yine olursa kullanıcı anlaşılır bir Türkçe mesaj görüyor.
- **`LlamaCppProvider`:** Sunucunun `/completion` ucundan cevabı akış olarak okur (SSE). Sohbet istemi verilirse hata verir, çünkü Base modele mesaj listesi gönderilmez.

## 4. Model yöneticisi: `app/llm/manager.py`
Ekran kartında 6 GB bellek var. Aynı anda yalnız **bir** büyük model sığıyor. Yönetici bu kuralı uygular (VRAM politikası):
- **V1:** Ministral 3B'den 8B'ye geçilirken 3B bellekten indirilir.
- **V2:** BİLGE açılmadan önce Ollama'daki sohbet modelleri indirilir, ardından "BİLGE yükleniyor…" mesajı gider.
- **V3:** BİLGE'den Ollama'ya dönülünce llama-server kapatılır.
- **V4:** Embedding modeline dokunulmaz, çünkü arama için her zaman gerekiyor.
- BİLGE 15 dakika kullanılmazsa kendiliğinden kapanır.

Gerçek ekran kartında 3B → BİLGE → 8B → 3B geçişi denendi. Hiçbir adımda bellek hatası çıkmadı; en yüksek kullanım 5.513 MiB oldu (sınır 6.141).

`statuses()` her modelin durumunu verir: `ready` (hazır), `loading` (yükleniyor), `offline` (Ollama kapalı), `missing` (indirilmemiş ya da `.env`'de yolu yok). Arayüzdeki model seçici (Faz 6) bunu gösterecek.

## 5. İstem şablonları: `app/rag/prompting/`
v1'de istem metni Python kodunun içinde `+=` ile parça parça kuruluyordu. Şimdi her istem **ayrı bir dosya** ve **sürümlü**:
```
templates/rag_chat@v1.md    ← v1'in istemi, harfi harfine aynı
templates/rag_chat@v2a.md   ← yeni yapı + numaralı kaynaklar
templates/rag_chat@v2b.md   ← v2a + "kaynak numarasını yaz" kuralı
templates/rag_chat@v2c.md   ← v2b + sayı ve olumsuzluk kuralları
templates/rag_base@v1.md    ← BİLGE için örnekli (few-shot) metin
templates/general_*.md      ← doküman seçilmeden yapılan genel sohbet
```
Dosyanın başında ayarlar var (`family: chat`, `stop: [...]`), altında `## system`, `## user` ya da `## prompt` bölümleri. `{{sources}}` ve `{{question}}` yer tutucularına kaynaklar ve soru yerleştirilir.

**Neden v2 tek seferde değil de a/b/c diye üç adımda?** v1'den bir ders var: uzun bir "önce bul, sonra cevapla" kuralı 3B'yi kötüleştirmişti. Küçük model uzun talimatta kaybolabiliyor. Bu yüzden her adımda tek bir şey ekleniyor ve hangi eklemenin işe yarayıp hangisinin zarar verdiği ölçülüyor.

**Kaynak biçimi (`context.py`):**
- v1 biçimi: `[Sayfa 3]` ve altında metin. Dosya adı yok; iki doküman seçiliyse model hangisini okuduğunu bilmiyor.
- Numaralı biçim: `[1] isg_kanunu_6331.pdf · sayfa 3`. Model cevabın sonuna `[1]` yazarsa, arayüz o kaynağı gösterebilir.

**Token bütçesi:** Modelin penceresi 4.096 token. Bunun 512'si cevaba ayrılır, şablon, soru ve geçmiş de yer tutar; kalan alan kaynaklarındır. Sığmayan kaynak varsa **en alakasız olandan** başlanarak atılır. Token sayısı tahminle bulunur: Türkçe metinde Ministral'in token başına yaklaşık 2,95 karakter okuduğu ölçüldü; güvenli tarafta kalmak için 2,5 kullanılıyor.

**Güvence testi:** `rag_chat@v1` şablonunun ürettiği mesajlar, v1'in `rag_mesajlari` fonksiyonunun çıktısıyla karakteri karakterine karşılaştırılıyor. Böylece "v1 istemi" dendiğinde gerçekten v1 istemi ölçülüyor.

## 6. Cevabın son işlemi: `app/rag/generation/postprocess.py`
Model cevabını bitirince üç soru soruluyor:
1. **"Dokümanda yok" mu dedi?** v1 bunu `"dokümanda yok" in cevap` diye arıyordu. Ama modeller bunu farklı biçimlerde söylüyor: "Kaynaklarda bu bilgi bulunmuyor", "Dokümanda belirtilmemiş", BİLGE'nin "cevaplanmamıştır"ı. Yeni yöntem metni önce sadeleştiriyor (küçük harf, `**` gibi işaretler atılıyor), sonra bu kalıpların hepsini tanıyor. İki incelik var:
   - **Olumsuz ek:** "belirtilmiş" olumlu, "belirtilmemiş" olumsuz; ikisini karıştırmamak için olumsuz ekler tek tek yazıldı.
   - **Yalnız ilk cümleye bakılır:** Model cevabı verip sonuna "gerisi dokümanda yok" eklediyse bu bir cevaptır. "Dokümanda açıkça geçmiyor, **ancak** …" diye başlayan çekinceli cevaplar da bilgi verdiği için cevap sayılır.

   Kural v1'in 1.134 gerçek cevabında denendi. v1 yöntemiyle 12 cevapta farklı sonuç verdi; 12'si de tek tek okundu ve hepsinde yeni yöntem haklı çıktı.
2. **Hangi kaynaklara atıf yaptı?** `[1]`, `[1][3]`, `[1, 3]`, `[1-3]` biçimleri okunur. Var olmayan bir kaynağa atıf (4 kaynak varken `[7]`) "geçersiz" listesine yazılır.
3. **Durum:** `answered` (cevaplandı), `not_found` (bulunamadı), `stopped` (kullanıcı durdurdu), `error` (hata).

## 7. Sohbet servisi: `app/services/chat.py`
Bir sorunun bütün yolculuğu burada (PLAN §4.7). `ChatService.ask()` bir **üreteç** (generator): her adımda bir olay `yield` eder ve API (Faz 4) bunları tarayıcıya anında iletir.
```
soru → son 3 soru-cevap (geçmiş) → devam sorusuysa arama metnini genişlet → kapsamdaki
dokümanlarda ara → şablonu seç (chat ya da base) → istemi kur → modeli hazırla → akış
→ son işlem → mesajı ve sorgu kaydını yaz
```
Olaylar:
| Olay | Ne zaman | İçinde ne var |
|---|---|---|
| `MetaEvent` | Arama bitince, cevaptan önce | arama metni, kaynaklar, model, istem sürümü |
| `StatusEvent` | Model hazırlanırken | "BİLGE yükleniyor…" |
| `TokenOut` | Cevap akarken | cevabın bir parçası |
| `DoneOut` | Sonda | mesaj numarası, durum, atıflar, ölçümler |
| `ErrorOut` | Hata olursa (o zaman `DoneOut` gelmez) | hata kodu ve Türkçe mesaj |

Dikkat edilen noktalar:
- **"BİLGE yükleniyor…" anında gitmeli.** BİLGE'nin açılması birkaç saniye sürüyor. Model hazırlığı ayrı bir iş parçacığında (thread) yapılıyor, böylece mesaj yükleme bitmeden ekrana ulaşıyor.
- **Kullanıcı durdurursa ya da sekmeyi kapatırsa** yarım cevap kaybolmaz, `stopped` olarak kaydedilir. Ama yarım ve hatalı cevaplar sonraki sorularda modele "geçmiş" olarak verilmez; model yarım cümleyi kendi söylediği sanıp üstüne kurmasın.
- **Kapsam boşsa** (hiç doküman seçilmediyse) arama yapılmaz, genel sohbet şablonu kullanılır.
- **Ölçümler:**
  - `retrieval_ms`: arama süresi.
  - `ttft_ms`: soru gönderildikten ilk kelimeye kadar geçen süre, yani kullanıcının beklediği süre.
  - `llm_ttft_ms`: yalnız modelin ilk kelime süresi.
  - `total_ms`, token sayıları ve `index_version`.
  - Her soru ayrıca `query_logs` tablosuna tam istem ve ayarlarla yazılır. Bu tablo v1'deki `kayit.csv`'nin yerini alıyor; Excel açıkken yazılamama sorunu da artık yok.

**Depo (`storage/repositories/conversations.py`):** Sohbet ve mesajları SQLite'ta tutar. Sohbetin başlığı ilk sorudan otomatik konur (en fazla 60 karakter, kelime ortasında kesmez). Sohbet silinince mesajları da silinir, ama sorgu kayıtları araştırma verisi olduğu için kalır.

**Testler:** 10 bütünleşme testi. Model sahte, geri kalan her şey (SQLite, Chroma, hibrit arama, şablonlar) gerçek. Normal cevap, devam sorusu, BİLGE, iptal, bağlantı kopması ve model hatası senaryolarının hepsi deneniyor.

## 8. Cevapları ölçmek: `eval/runners/generation.py`
63 soru, uygulamanın kendi hattıyla (`ChatService`) soruldu: aynı arama, aynı şablon, aynı son işlem. Devam sorularında önce önceki sorular aynı sohbette soruldu, gerçek kullanımdaki gibi.

**Puanı kim veriyor?** v1'de puanları tek bir kişi elle vermişti; bu bir sınırlılıktı. Şimdi Ministral 8B **hakem** olarak 0/1/2 puan veriyor. Ama hakeme körü körüne güvenilmedi, önce **sınandı**: v1'in elle puanlanmış 456 cevabını hakem de puanladı, iki puan karşılaştırıldı.
- İlk hakem istemi (h1) cömert çıktı: insanın "kısmen doğru" (1) dediği cevapların çoğuna 2 verdi.
- İkinci istem (h2) önce beklenen cevabın önemli öğelerini (sayı, süre, istisna…) düşündürüyor. Uyum ölçüsü Cohen κ 0,73 (iyi), ağırlıklı κ 0,90 (çok iyi). Kapı tabanlarını da insanla birebir aynı buldu: 3B 91, 8B 97.

**Sonuç** (ayrıntı: `eval/results/F3_uretim.md`):
| | Puan /114 | Gerçek "yok" | Yanlış "yok" |
|---|---|---|---|
| 3B, v1 istemi, yoğun arama | 90 | 6/6 | 4 |
| 3B, v1 istemi, hibrit arama | 86 | 5/6 | 6 |
| 3B, v2b istemi (en iyi v2) | 106 | **2/6** | 0 |
| 8B, v1 istemi | 99 | 6/6 | 4 |
| BİLGE 9B | 70 | 5/6 | 7 |

**Bu tablodan çıkan iki ders:**
1. **Daha yüksek puan her zaman daha iyi değil.** v2 istemleri cevabı olan sorularda çok daha başarılı. Ama cevabı olmayan sorularda **uyduruyor**: "GPT-4 175 milyar parametre" diyor, oysa doküman bunu söylemiyor. Bir doküman asistanı için uydurmak, "bilmiyorum" demekten çok daha kötü. Bu yüzden kalite kapısı "yok" sorularında 6/6 istiyor ve v2 istemleri varsayılan olmadı.
2. **Aramayı iyileştirmek cevabı iyileştirmeyebilir.** Faz 2'de hibrit arama Recall@4'ü artırmıştı. Ama 3B, hibrit aramanın getirdiği parça düzeniyle daha kötü cevap verdi. Kural "kapıyı geçmeyen değişiklik varsayılan olmaz" olduğu için varsayılan yeniden yoğun aramaya döndü (karar K-20). Hibrit kodda seçenek olarak duruyor.

Bunlar raporda "başarısız deney" diye saklanacak şeyler değil; tersine, ölçmenin neden gerekli olduğunu gösteren en iyi örnekler.
