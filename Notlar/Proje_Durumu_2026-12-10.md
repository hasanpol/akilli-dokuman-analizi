# Proje durumu (güncelleme: 10 Aralık 2026)

Bu dosya, projedeki her konunun işe başlamadan önce bilmesi gerekenleri içerir. Her aşama sonunda güncellenir.

## Aktif plan: Mükemmelleştirme Planı
10 Aralık'ta ürünü eksiksizleştirmek için 8 fazlık bir plan hazırlandı: `Notlar\Mukemmellestirme_Plani_2026-12-10.pdf` (Bağlam'da da var). Faz 0 bitti (10 Aralık). **Sıradaki iş: Faz 1 – Tek tıkla açılış** (`Baslat.bat` + masaüstü kısayolu).

| Faz | Konu | Durum |
|---|---|---|
| 0 | Sağlam zemin: Git, `rag.py`, baseline | Bitti (10 Aralık) |
| 1 | Tek tıkla açılış: `Baslat.bat` + masaüstü kısayolu | Sıradaki |
| 2 | Saçma cevapların teşhisi: kayıt, kaynak parçalar, geri bildirim | Başlamadı |
| 3 | Doküman kütüphanesi: çoklu PDF, kalıcı Chroma | Başlamadı |
| 4 | Sohbet hafızası: soruyu yeniden yazma, kalıcı sohbetler | Başlamadı |
| 5 | Cevap kalitesi: 50+ soruluk test seti, Recall@k, deneyler | Başlamadı |
| 6 | Sağlamlık: hata mesajları, ilerleme çubuğu | Başlamadı |
| 7 | Teslime hazırlık: README, demo, kurulum testi | Başlamadı |

**Numaralandırma:** Plandaki "Faz 0–7", aşağıdaki tamamlanmış "Arayüz Faz 1–6"dan farklıdır. "Faz N" dendiğinde plandaki faz kastedilir.

## Faz 0 sonucu (10 Aralık)
- **Git:** Git for Windows 2.56.1 kuruldu (editör VS Code, dal adı `main`), `user.name` / `user.email` global ayarlı. Depo `C:\Bitirmeprojesi`, VS Code Source Control ile yönetiliyor. `.gitignore`: `.venv/`, `__pycache__/`. GitHub'a bağlı değil (sadece yerel).
- **Commit'ler:** 1) "Arayüz tamamlandı" (baseline dahil) 2) "Faz 0: RAG kodu rag.py'ye taşındı". Kural: her anlamlı adımdan sonra commit; yedek dosya kopyalama yok.
- **`Kod\rag.py` (RAG motoru):** Ayarlar en üstte (`PARCA_BOYUTU=500`, `ORTUSME=50`, `EMBEDDING_MODELI="embeddinggemma"`, `K=4`) ve `SISTEM_TALIMATI`. Fonksiyonlar: `pdf_oku(pdf_verisi)` (baytlar → sayfa Document'ları), `parcala(sayfalar)`, `vektor_db_olustur(parcalar)` (bellekte Chroma), `parca_ara(vektor_db, soru, k=K)`, `baglam_hazirla(bulunanlar)` → `(baglam, kaynak_sayfalar)`, `rag_mesajlari(soru, baglam)` → mesaj listesi.
- `arayuz.py` ve `test_calistir.py` artık `from rag import ...` kullanıyor; PDF okuma/parçalama/arama/istem kodu içlerinde yok. Model çağrısı (`ChatOllama`) ikisinde kaldı (arayüzde akış, testte süre ölçümü). Arama Denemesi sekmesi `parca_ara(..., k=3)`.
- **Doğrulama:** Refactoring sonrası test: retrieval 15/15, getirilen sayfalar aynı, 36/36 cevap harfi harfine aynı, süre/hız gürültü düzeyinde (3B 0,68 sn / 76,7 t/s; 8B 4,12 sn / 13,7 t/s). Arayüz de denendi, çalışıyor.
- `arayuz_orjinal.py` silindi (ilk commit'te duruyor).
- Bu adımı Claude Code değil, proje thread'indeki Claude yaptı (dosyaları doğrudan yazdı).

## Şu anki durum
Arayüz görevinin 5 fazı 2 Aralık'ta bitti. 7 Aralık'ta arayüzün **görünümü** Claude Code ile yenilendi (Çukurova Üniversitesi teması, sekmeler, PDF yüklemenin mesaj kutusuna taşınması). RAG mantığı değişmedi.

Hocanın gerçek dokümanları henüz `Veri` klasöründe yok. Sıradaki büyük adım, dokümanlar gelince sistemi onlarla denemek. Hasan yeni arayüz fikirleri gelirse görünüm güncellemelerine devam edebilir.

| Arayüz fazı | İş | Durum |
|---|---|---|
| 1 | Streamlit sohbet ekranı, akan cevap, sohbet geçmişi, sistem talimatı | Bitti |
| 2 | Kenar menüsü: model seçimi (3B/8B), temperature, sohbeti temizle | Bitti |
| 3 | PDF yükleme, sayfa sayfa okuma (PyMuPDF), okunan metin ve parçaları gösterme | Bitti |
| 4 | RAG: parçalama, embedding, Chroma, k=4 arama, kaynak sayfa gösterimi | Bitti |
| 5 | 18 soruluk test seti ile 3B ve 8B karşılaştırması, Faz 5 raporu | Bitti |
| 6 | Arayüz görünümü: Çukurova teması, sekmeler, mesaj kutusundan PDF yükleme | Bitti (7 Aralık) |

## Arayüzün şu anki hâli (Arayüz Faz 6 sonrası)
- **Sekme başlığı:** "Hasan PÖL 2023238064 BİTİRME ÖDEVİ". **Sayfa başlığı:** "Akıllı Doküman Analizi".
- **Renkler:** Siyah, beyaz, Çukurova yeşili `#01692C` (logodan ölçüldü).
- **Arka plan:** `Gorseller\kampus.png`, hafif bulanık (blur 2px), %55 koyu katmanla, bütün ekranı kaplıyor.
- **Kenar menüsü:** Yarı saydam koyu gri. İçinde: ortalanmış büyük logo (`Gorseller\cu_logo.webp`, 200 px), model seçimi, temperature, "Sohbeti temizle", PDF bilgileri (sayfa, karakter, parça sayısı) ve "PDF'i kaldır" butonu.
- **Ana ekran sekmeleri:** Sohbet · PDF Metni · Parçalar · Arama Denemesi (arama k=3). PDF yoksa diğer üç sekmede "Önce bir PDF yükle." uyarısı çıkıyor.
- **Sohbet balonları:** Yazı kadar geniş (en fazla %75). Kullanıcı sağda, saydam yeşil, beyaz yazı. Asistan solda, saydam beyaz, siyah yazı.
- **Mesaj kutusu:** Yarı saydam, arkası ekstra bulanık. Hem soru hem PDF alıyor: `st.chat_input(accept_file=True, file_type=["pdf"])`. Yükleme düğmesi (+) sağda, büyütülmüş yeşil gönder butonunun yanında.
- **Sağ alt köşe:** "Made By Hasan PÖL".

**PDF yükleme akışı (değişen kısım):** PDF artık kenar menüsünden değil, mesaj kutusundan geliyor. Gelen dosya bir kez işlenip `st.session_state`'e (`vektor_db`, `parcalar`, `sayfalar` vb.) kaydediliyor. Sonraki sorularda yeniden yükleme gerekmiyor. Aynı ada sahip PDF tekrar işlenmiyor. "PDF'i kaldır" bu kayıtları siliyor.

**Görünüm nerede tanımlı:**
- `.streamlit\config.toml`: Tema renkleri (koyu tema, yeşil vurgu, kenar menüsü renkleri).
- `arayuz.py` içindeki `TASARIM_CSS`: Tema ayarlarıyla yapılamayan her şey (arka plan, saydamlık, balonlar, buton boyutu, sağ alt yazı). Her kuralın üstünde Türkçe açıklama var. Ortak yarı saydam renk `--yari-saydam-zemin` değişkeninde, tek yerden değiştirilebiliyor.
- **Dikkat:** CSS, Streamlit'in iç adlarına (`data-testid`) dayanıyor. Streamlit güncellenirse bozulabilir. Streamlit sürümü 1.68.0'da kalmalı, güncelleme gerekirse görünüm yeniden kontrol edilmeli.

## Dosyalar
- `Kod\arayuz.py`: Streamlit RAG arayüzü, en güncel hâl (Arayüz Faz 6 görünümüyle). Çalıştırma: VS Code terminalinde `streamlit run Kod\arayuz.py`. Görselleri `Gorseller\...` yoluyla okuduğu için terminal `C:\Bitirmeprojesi` klasöründe olmalı.
- `Kod\rag.py`: RAG motoru (Faz 0'da ayrıldı, yukarıya bak).
- `Kod\test_calistir.py`: Test setini iki modele sorup süre ve hız ölçen betik. Sonuçları `Veri\sonuclar.csv` dosyasına yazar. Arayüz Faz 6'da değişmedi. 10 Aralık'ta klasörde yoktu, 7 Aralık'taki birebir kopyasından geri kondu.
- `Notlar\arayuz_ilk_hali.py`: Görünüm değişikliklerinden önceki ilk arayüz (referans için).
- `arayuz_yedek2.py`–`arayuz_yedek5.py` ve `ilk_test.py` 10 Aralık'ta silindi.
- `.streamlit\config.toml`: Tema ayarları.
- `Gorseller\kampus.png` (1445x1089): Arka plan fotoğrafı. `Gorseller\cu_logo.webp` (3840x3840, şeffaf): Üniversite logosu.
- `Veri\deneme.pdf`: Test dokümanı (LLM ve RAG Kavram Sözlüğü, 4 sayfa, 18 parça).
- `Veri\test_seti.csv`: 18 soru (15'i dokümanda, 3'ü dokümanda yok). Ayraç `;`.
- `Veri\sonuclar.csv`, `Veri\sonuclar_puanli.csv`: Ham ve elle puanlanmış sonuçlar.
- `Notlar\Faz5_Raporu_2026-12-02.docx`: Karşılaştırma raporu.
- `Notlar\Calisma_Rehberim_2026-12-07.pdf`: Claude, Project ve VS Code çalışma rehberi.
- `Notlar\Mukemmellestirme_Plani_2026-12-10.pdf`: 8 fazlık mükemmelleştirme planı.

## RAG ayarları (arayüz ve test aynı, Arayüz Faz 6'da değişmedi)
PyMuPDF ile sayfa sayfa okuma · `RecursiveCharacterTextSplitter` parça 500 karakter, örtüşme 50 · embedding modeli `embeddinggemma` (Ollama) · Chroma bellekte · k=4 · temperature 0 (varsayılan) · RAG isteminde geçmiş gönderilmiyor · "Bu bilgi dokümanda yok." kuralı.

## Arayüz Faz 5 sonuçları: 3B–8B karşılaştırması (deneme.pdf, 18 soru)
| Ölçüt | 3B | 8B |
|---|---|---|
| Doğruluk puanı (en çok 36) | 29 (%81) | 34 (%94) |
| Sadakat (en çok 18) | 18 | 17 |
| "Dokümanda yok" soruları | 3/3 | 3/3 |
| Ortalama cevap süresi | 0,67 sn | 4,13 sn |
| Ortalama hız | 76,4 token/sn | 13,8 token/sn |

Retrieval (sayfa bazında) 15/15. Ama 15. soruda doğru sayfa gelmesine rağmen doğru parça gelmedi ve iki model de cevabı bulamadı. Sayfa bazlı ölçüt kaba kalıyor.

Gözlemler: 3B Türkçede daha kusurlu (bozuk ifade, uydurma kelime, zamir karıştırma, kendiyle çelişme). 8B daha doğru ama daha uzun cevap veriyor ve bir soruda doküman dışı bilgi ekledi. 8B, 6 GB VRAM'e tam sığmadığı için yavaş.

## Sonuçların sınırları (raporda belirtilmeli)
1. Test dokümanı kısa, düzgün metinli, tablosuz ve Hasan'ın tanıdığı bir doküman. Sorular da dokümanı bilerek yazıldı.
2. 18 soru küçük bir örneklem. İfade "bu test setinde" olmalı.
3. Doğruluk ve sadakat puanlamasını tek kişi elle yaptı.
4. Retrieval ölçütü sayfa bazında. Parça bazında ölçmek daha sağlıklı olur.

## Hocanın dokümanları gelince olası sorunlar
- **Birden fazla PDF:** Mesaj kutusu şu an tek PDF alıyor (`gonderi.files[0]`). Çoklu yükleme gerekebilir.
- **Uzun dokümanlar:** Her yeni PDF'te tüm parçalar yeniden embedding'e çevriliyor, Chroma bellekte. Uzun dokümanda bekleme artar. Kalıcı Chroma (diske kaydetme) düşünülebilir.
- **Taranmış PDF:** Metin resimse PyMuPDF boş metin döner, OCR gerekir. Yüklemede karakter sayısının sıfıra yakın çıkması bunun işareti.
- **Tablolar:** Parçalama tablo satırlarını başlıklarından ayırabilir.
- **Word/Excel:** Doküman PDF değilse okuma kodu ve `file_type` listesi genişletilmeli.
- Yeni dokümana göre yeni test seti hazırlanmalı. Parça boyutu ve k yeniden denenebilir.

## Ortam (değiştirme)
- Proje klasörü: `C:\Bitirmeprojesi` (alt klasörler: `Kod`, `Veri`, `Notlar`, `Gorseller`, `.streamlit`). Yolda Türkçe karakter, boşluk ve OneDrive yok. Yeni dosya adlarında da olmamalı.
- Python 3.13, sanal ortam `C:\Bitirmeprojesi\.venv`. Kütüphane listesi `requirements.txt` içinde. Arayüz Faz 6'da yeni kütüphane kurulmadı.
- Kurulu: langchain, langchain-ollama, langchain-text-splitters, langchain-chroma, chromadb, pymupdf, pymupdf4llm, ollama, streamlit (1.68.0).
- Ollama modelleri: `ministral-3:3b`, `ministral-3:8b`, `embeddinggemma`.
- **Editör: VS Code.** Proje klasörü açık, Python eklentisi kurulu, yorumlayıcı `.venv (3.13.17)`.
- **Claude Code:** VS Code eklentisi olarak kurulu (7 Aralık), Claude.ai aboneliğiyle giriş yapıldı, izin modu Auto.

## Çalıştırma rutini (VS Code)
- Normal Python dosyası: dosyayı aç, sağ üstteki ▶ butonuna bas.
- Streamlit ve test betiği: **Terminal → New Terminal** (satır başında `(.venv)` görünmeli), sonra `streamlit run Kod\arayuz.py` ya da `python Kod\test_calistir.py`. Terminal `C:\Bitirmeprojesi` klasöründe olmalı.
- Adres `localhost:8501` yerine 8502 olursa arka planda başka bir Streamlit açık kalmış demektir. Bütün terminallerde Ctrl + C, sonra tek terminalde yeniden başlat.
- Yeni dosya: Sol panelde `Kod` klasörüne sağ tık → **New File**, `.py` uzantısıyla.

## Claude Code ile çalışma yöntemi
- Hasan istediğini günlük dille anlatıyor, mesaj Claude Code'a gönderilecek biçime çevrilip yapıştırılıyor.
- Yedek artık Git ile: değişiklikten önce commit atılmış olmalı (dosya kopyası alınmıyor). Kurallar: RAG mantığına ve model ayarlarına dokunma, yeni kütüphane kurma, Streamlit'i Claude Code çalıştırmasın (Hasan çalıştırır).
- Hasan sonucu ekran görüntüsüyle kontrol edip düzeltme istiyor.

## Hasan'la çalışırken dikkat
- Python'a yeni başladı. Kod dosyada yaşar, terminale yazılmaz. Hangi şeyin terminal komutu, hangisinin dosyaya yazılacak kod olduğunu açıkça belirt.
- Talimatları VS Code'a göre ver.
- Hoca kodu soracak. `arayuz.py` Arayüz Faz 6'da büyük ölçüde değişti (CSS, sekmeler, mesaj kutusundan PDF yükleme). **Öncelik: Hasan'ın özellikle PDF yükleme akışını (`st.chat_input(accept_file=True)` → `gonderi.files` → `st.session_state`) ve CSS'in genel mantığını açıklayabilmesi.** `test_calistir.py`'yi de satır satır açıklayabilmeli.
- Yeni kod yazarken her parçayı açıkla, ara sıra Hasan'a anlattır.
