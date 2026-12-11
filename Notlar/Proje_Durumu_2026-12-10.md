# Proje durumu (güncelleme: 11 Aralık 2026, Faz 7 sonrası)

Bu dosya, projedeki her konunun işe başlamadan önce bilmesi gerekenleri içerir. Her aşama sonunda güncellenir.

## Aktif plan: Mükemmelleştirme Planı
10 Aralık'ta ürünü eksiksizleştirmek için 8 fazlık bir plan hazırlandı: `Notlar\Mukemmellestirme_Plani_2026-12-10.pdf` (Bağlam'da da var). Faz 0–5 bitti (10 Aralık), Faz 6 ve Faz 7 bitti (11 Aralık). **Plan tamamlandı.** Sıradaki iş: hocanın gerçek dokümanlarıyla deneme, rapor ve sunum (demo senaryosu `Notlar\Demo_Senaryosu.md`).

| Faz | Konu | Durum |
|---|---|---|
| 0 | Sağlam zemin: Git, `rag.py`, baseline | Bitti (10 Aralık) |
| 1 | Tek tıkla açılış: `Baslat.bat` + masaüstü kısayolu | Bitti (10 Aralık) |
| 2 | Saçma cevapların teşhisi: kayıt, kaynak parçalar (kısa sürüm) | Bitti (10 Aralık) |
| 3 | Doküman kütüphanesi: çoklu PDF, kalıcı Chroma | Bitti (10 Aralık) |
| 4 | Sohbet hafızası: devam soruları, kalıcı sohbetler | Bitti (10 Aralık) |
| 5 | Cevap kalitesi: 50+ soruluk test seti, Recall@k, deneyler | Bitti (10 Aralık) |
| 6 | Sağlamlık: hata mesajları, ilerleme çubuğu | Bitti (11 Aralık) |
| 7 | Teslime hazırlık: README, demo, kurulum testi | Bitti (11 Aralık) |

**Numaralandırma:** Plandaki "Faz 0–7", aşağıdaki tamamlanmış "Arayüz Faz 1–6"dan farklıdır. "Faz N" dendiğinde plandaki faz kastedilir.

## Faz 0 sonucu (10 Aralık)
- **Git:** Git for Windows 2.56.1 kuruldu (editör VS Code, dal adı `main`), `user.name` / `user.email` global ayarlı. Depo `C:\Bitirmeprojesi`, VS Code Source Control ile yönetiliyor. `.gitignore`: `.venv/`, `__pycache__/`. GitHub'a bağlı değil (sadece yerel).
- **Commit'ler:** 1) "Arayüz tamamlandı" (baseline dahil) 2) "Faz 0: RAG kodu rag.py'ye taşındı". Kural: her anlamlı adımdan sonra commit; yedek dosya kopyalama yok.
- **`Kod\rag.py` (RAG motoru):** Ayarlar en üstte (`PARCA_BOYUTU=500`, `ORTUSME=50`, `EMBEDDING_MODELI="embeddinggemma"`, `K=4`) ve `SISTEM_TALIMATI`. Fonksiyonlar: `pdf_oku(pdf_verisi)` (baytlar → sayfa Document'ları), `parcala(sayfalar)`, `vektor_db_olustur(parcalar)` (bellekte Chroma), `parca_ara(vektor_db, soru, k=K)`, `baglam_hazirla(bulunanlar)` → `(baglam, kaynak_sayfalar)`, `rag_mesajlari(soru, baglam)` → mesaj listesi.
- `arayuz.py` ve `test_calistir.py` artık `from rag import ...` kullanıyor; PDF okuma/parçalama/arama/istem kodu içlerinde yok. Model çağrısı (`ChatOllama`) ikisinde kaldı (arayüzde akış, testte süre ölçümü). Arama Denemesi sekmesi `parca_ara(..., k=3)`.
- **Doğrulama:** Refactoring sonrası test: retrieval 15/15, getirilen sayfalar aynı, 36/36 cevap harfi harfine aynı, süre/hız gürültü düzeyinde (3B 0,68 sn / 76,7 t/s; 8B 4,12 sn / 13,7 t/s). Arayüz de denendi, çalışıyor.
- `arayuz_orjinal.py` silindi (ilk commit'te duruyor).
- Bu adımı Claude Code değil, proje thread'indeki Claude yaptı (dosyaları doğrudan yazdı).

## Faz 1 sonucu (10 Aralık)
- **`C:\Bitirmeprojesi\Baslat.bat`** (Hasan kendisi yazdı, 3 satır): `@echo off` · `cd /d C:\Bitirmeprojesi` · `.venv\Scripts\python.exe -m streamlit run Kod\arayuz.py`. Sanal ortamın Python'unu doğrudan çağırıyor, aktivasyon gerekmiyor.
- **`Gorseller\cu_logo.ico`**: `cu_logo.webp`'den çevrildi (Claude, Pillow ile; 16–256 px, 7 boyut).
- **Masaüstü kısayolu** "Akıllı Doküman Analizi": `Baslat.bat`'ı gösteriyor, simgesi `cu_logo.ico`, Çalıştır: "Simge durumuna küçültülmüş" (siyah pencere görev çubuğunda bekler). Kısayol proje klasörü dışında olduğu için Git'te yok; bilgisayar değişirse Gönder → Masaüstü ile yeniden yapılır.
- **Test:** Çift tıklayınca arayüz açılıyor; siyah pencere kapanınca uygulama duruyor (F5'te "bağlanamıyor").
- **Commit 3:** "Faz 1: masaüstü başlatıcı".
- Kod geliştirirken yine VS Code terminali kullanılmalı (hatalar orada okunur). Kısayol günlük kullanım ve hocaya gösterim için. Ollama açık değilse uygulama hata verir (Faz 6'da ele alınacak). Kısayolla açılmış bir Streamlit açıkken VS Code'dan başlatılırsa port 8502 olur.

## Faz 2 sonucu (10 Aralık, kısa sürüm)
- **Kapsam kararı (Hasan):** Kısa sürüm. Kayıt + "Kullanılan parçalar" kutusu yapıldı. 👍/👎 (`st.feedback`), kötü cevap toplama ve sınıflandırma **yapılmadı**. Hasan'ın görüşü: saçma cevapların ana sebebi 3B modelin zayıflığı. Karşı kanıt not edildi: Faz 5'te 15. soruda 8B de bulamadı (arama hatası). Raporda "hata analizi" bölümü ölçüme değil bu gözleme dayanacak.
- **`Kod\kayit.py` (yeni):** `kayit_yaz(...)` her soruyu `Veri\kayit.csv`'ye bir satır olarak ekler (`;` ayraç, utf-8-sig, ondalık virgül). Sütunlar: tarih_saat, model, sicaklik, pdf, soru, kaynak_sayfalar, parcalar (modele giden parçaların tam metni), cevap, sure_sn, istem_token, cevap_token. Excel dosyayı açık tutarsa `PermissionError` yakalanır, arayüzde uyarı çıkar.
- **`arayuz.py` değişiklikleri:** `akisi_olc(akis, olcum)` üreteci akışı ekrana aktarırken son kısımdaki `usage_metadata`'dan token sayılarını alır. `time.perf_counter` ile süre. `parcalari_goster(...)` her cevabın altında "Kullanılan parçalar" expander'ı (sayfa no + tam metin); parçalar mesaj sözlüğünde `"parcalar"` anahtarıyla saklanıyor, geçmişte de görünüyor. "Dokümanda yok" cevabında kaynak caption gizlenir ama parçalar kutusu ve kayıt kalır (teşhis için).
- `Veri/kayit.csv` .gitignore'da (kişisel kullanım kaydı). `rag.py` değişmedi, 36 cevaplık test yeniden çalıştırılmadı.
- **Test (AppTest, 3B):** PDF'siz soru istem 83 token; PDF'li "Embedding nedir?" istem 788 token, 1,57 sn, doğru; "Türkiye'nin başkenti" → "Bu bilgi dokümanda yok." (516 token); PDF kaldırılınca geçmişte parçalı mesajlar varken hata yok. Gerçek uygulama açılıyor. **Gözlem:** PDF'li istem ~800 token, bağlam penceresinin dolması bu dokümanda olası değil; Faz 4'te num_ctx kararı bu ölçümlerle verilecek.
- **Commit:** e3dcbed "Faz 2: kayıt ve kaynak gösterimi". Not: git arayuz.py'de satır sonu (CRLF/LF) farkı yüzünden ~666 satır değişmiş gösteriyor, gerçek değişiklik 42 satır.
- Faz 2'yi proje thread'indeki Claude yazdı (dosyaları doğrudan), test ve commit'i Hasan'ın bilgisayarındaki Remote Control oturumu yaptı (Hasan tam yetki verdi).
- **Ürün kararı (Hasan, 10 Aralık):** PDF yüklenmeden soru sorulunca **genel sohbet devam eder** (şu anki hâli; geçmiş modele gider). Diğer seçenekler ("Önce doküman yükle" uyarısı, "dokümana dayanmıyor" etiketi) seçilmedi.

## Faz 3 sonucu (10 Aralık)
- **Kalıcı kütüphane:** Chroma artık diskte: `Veri\vektor_db` (koleksiyon `kutuphane`). Yüklenen PDF'lerin kopyaları `Veri\dokumanlar\<parmak_izi>.pdf` (PDF Metni sekmesi buradan okur). İki klasör de `.gitignore`'da (PDF'lerden yeniden üretilebilir). Kütüphane listesi ayrı dosyada tutulmuyor, Chroma'daki etiketlerden çıkarılıyor (tek bilgi kaynağı).
- **Metadata:** her parçada `dosya`, `parmak_izi` (SHA-256'nın ilk 16 karakteri, `hashlib`), `sayfa`, `sayfa_sayisi`, `parca_no`. Parça kimliği `<parmak_izi>_<parca_no>`.
- **`rag.py` yeni fonksiyonlar:** `parmak_izi_hesapla`, `kutuphaneyi_ac`, `kutuphanede_var_mi`, `dokuman_ekle` (0 parça = metinsiz/taranmış PDF), `kutuphane_listesi`, `dokuman_sil`, `dokuman_parcalari`, `dokuman_sayfalari`, `kutuphanede_ara` (filtre `{"parmak_izi": {"$in": secili_izler}}`), `kaynaklari_yaz` ("deneme.pdf – s. 1, 3; kanun.pdf – s. 5"). Eski fonksiyonlar aynen duruyor, `test_calistir.py` onları (bellekte Chroma) kullanıyor.
- **`arayuz.py`:** `@st.cache_resource` ile kütüphane bir kez açılıyor. `st.chat_input(accept_file="multiple")`; aynı parmak izi gelirse toast "Bu doküman zaten kütüphanede". Kenar menüsünde "Kütüphane": her doküman için "aramaya kat" kutucuğu, "x sayfa · y parça", 🗑 silme. Hiçbiri işaretli değilse genel sohbet. PDF Metni ve Parçalar sekmelerinde doküman seçimi; Arama Denemesi sadece işaretli dokümanlarda. "Kullanılan parçalar" kutusunda dosya adı da var. Eski "Doküman" bölümü ve "PDF'i kaldır" kalktı (karakter sayısı gösterimi de).
- **`kayit.py`:** `kaynak_sayfalar` sütununa hazır kaynak metni, `pdf` sütununa işaretli doküman adları yazılıyor (sütun adları aynı).
- **Bilinçli karar:** Modele giden istemdeki etiket `[Sayfa N]` değiştirilmedi (dosya adı yok), regresyon temiz ölçülsün diye. Dosya adını isteme eklemek Faz 5'te denenebilir.
- **İkinci test dokümanı:** `Veri\isg_kanunu_6331.pdf` (6331 sayılı İSG Kanunu, mevzuat.gov.tr, 28 sayfa, 72.017 karakter, 168 parça). Site normal curl'e cevap vermedi, tarayıcı User-Agent'ı ile indi.
- **Regresyon testi:** retrieval 15/15, 36/36 cevap ve getirilen sayfalar birebir aynı. Süre 3B 0,68 sn / 76,0 t/s; 8B 4,34 sn / 13,1 t/s (gürültü).
- **Uçtan uca test (AppTest, gerçek Ollama, 3B):** İki PDF tek gönderide 6,0 sn'de işlendi (18 + 168 parça). Kopya ad ile tekrar yükleme → uyarı. "Embedding nedir?" → doğru, kaynak deneme.pdf – s. 2, 3. "İşveren risk değerlendirmesi yapmak zorunda mı?" → "Evet, işveren risk değerlendirmesi yapmakla yükümlüdür.", kaynak isg_kanunu_6331.pdf – s. 3, 8, 20. **Yeniden açılış 2,3 sn** (ilk işleme 6,0 sn), PDF'ler yeniden işlenmedi. Kanun silinince aynı soru → "Bu bilgi dokümanda yok." Hiç işaret yokken genel sohbet çalıştı. Gerçek uygulama açıldı (HTTP 200). Test satırları kayit.csv'den çıkarıldı. Kütüphanede şu an deneme.pdf ve kanun var.
- **Rapor için (Sistem tasarımı):** kalıcı vektör DB, metadata, filtreli arama; ilk işleme 6,0 sn vs yeniden açılış 2,3 sn (186 parça).
- **Dikkat:** Embedding modeli değişirse kütüphane silinip (`Veri\vektor_db`, `Veri\dokumanlar`) PDF'ler yeniden yüklenmeli.
- **Commit:** 974b03b "Faz 3: doküman kütüphanesi". Kod açıklama notu: proje dosyalarında `faz3/Faz3_Kod_Aciklamasi.md`.
- Faz 3'ü proje thread'indeki Claude yazdı; test ve commit'i Remote Control oturumu yaptı.

## Faz 4 sonucu (10 Aralık)
- **num_ctx = 4096** (`rag.py` `NUM_CTX`, arayüzdeki `ChatOllama`'ya verildi). Model 262.144'e kadar destekliyor; 4096 ile `ollama ps` 2,7 GB, %100 GPU. Gerekçe: Faz 2 kaydında PDF'siz sohbet istemi 11 soruda 3310 token'a çıkmıştı; ölçülen en büyük PDF'li istem ~1100.
- **Geçmiş penceresi:** `gecmisi_kisalt` (son `GECMIS_SAYISI=3` soru-cevap, sadece role/content). Genel sohbette ve RAG cevabında kullanılıyor. 24 mesajlık sohbette istem 724–1074 token'da sabit, cevaplar Türkçe, "dokümanda yok" kuralı korunuyor.
- **`rag_mesajlari(soru, baglam, gecmis=None)`:** geçmiş verilmezse liste Faz 0 ile birebir aynı (test_calistir.py böyle çağırıyor).
- **Devam soruları – karar (Hasan): soruları birleştirme.** `arama_sorusu_birlestir`: soruda bağlantı kelimesi varsa (`devam_sorusu_mu`, `BAGLANTI_KELIMELERI`: bu, bunun, peki, neden...) son 2 kullanıcı sorusu + yeni soru birleşik metinle aranır; modele asıl soru + son 3 soru-cevap gider. Bağlantı kelimesi yoksa soru aynen aranır (konu değişimi sorunu böyle çözüldü: İSG'den sonra "Embedding nedir?" kanuna çekiliyordu). Birleşik metin "Kullanılan parçalar" kutusunda "Aramada kullanılan metin" olarak görünüyor.
- **Soruyu yeniden yazma (plandaki yol) denendi, seçilmedi:** `soruyu_yeniden_yaz` + `YENIDEN_YAZMA_TALIMATI` (few-shot, 3 örnek) + `ilk_soru_satiri` güvenlik kemeri rag.py'de karşılaştırma için duruyor. 3B soruyu cevaplıyor/uzatıyor/uyduruyor, bir kez örnekteki "Ankara'nın nüfusu"nu soruya karıştırdı. 8B temiz ama 3B ile birlikte her devam sorusu ~35–40 sn (iki model 6 GB VRAM'e sığmıyor, tahmin).
- **Devam testi:** `Kod\devam_testi.py`, `Veri\devam_test_seti.csv` (7 zincir: 10 devam sorusu + 2 kontrol). 10 devam sorusunda doğru: önce 5/10 · 3B yeniden yazma ilk istem 4/10 · örnekli istem 7/10 · 8B yeniden yazma 8/10 · birleştirme 8/10 (son çalıştırmada 7/10 + 1 çelişkili; ±1 gürültü). Kontroller (konu dışı, konu değişimi) birleştirmede geçti. Sonuç dosyaları: `devam_sonuclari_ilk.csv`, `_2`, `_3`, `devam_sonuclari.csv` (son). 2.1 ("maliyet yansıtılabilir mi") doğru parça gelse de 3B "yok" diyor: üretim hatası, Faz 5'e.
- **Kalıcı sohbetler:** `Kod\sohbetler.py` → `Veri\sohbetler\<YYYYMMDD_HHMMSS>.json` (kimlik, baslik = ilk sorunun 40 karakteri, mesajlar). Kenar menüsünde "Sohbetler": ➕ Yeni sohbet (eski "Sohbeti temizle"nin yerine), ⬇ Sohbeti indir (.md), sohbet düğmeleri (açık olan yeşil) ve 🗑. Her cevaptan sonra kaydediliyor; ilk soruda `st.rerun()` ile listeye ekleniyor. AppTest: yeniden açılışta 24/24 mesaj geri geldi, silme çalıştı.
- **kayit.py:** yeni sütun `arama_sorusu` (soru'dan sonra). Faz 2 kaydı `Veri\kayit_faz2.csv`'ye ayrıldı; `.gitignore`: `Veri/kayit*.csv`, `Veri/sohbetler/`.
- **Regresyon:** retrieval 15/15, 36/36 cevap ve getirilen sayfalar birebir aynı; 3B 0,67 sn / 76,7 t/s, 8B 3,99 sn / 14,4 t/s.
- 10 Aralık'ta kütüphane boş bulundu (sebebi bilinmiyor); deneme.pdf ve isg_kanunu_6331.pdf yeniden eklendi.
- **Rapor için:** devam soruları tablosu (yöntem karşılaştırması), "önce ölç" örneği; sınırlar: 10 soru, tek puanlayıcı, kural tabanlı devam sorusu tespiti ("Ya cezası?" gibi bağlantı kelimesiz soruları kaçırır).
- **Commit:** 5acf029 "Faz 4: sohbet hafızası" + 6a1997f "Faz 4: durum notu" (Hasan arayüzü denedi, onayladı).
- Kod açıklama notu: proje dosyalarında `faz4/Faz4_Kod_Aciklamasi.md`. Faz 4'ü proje thread'indeki Claude yazdı; test ve commit'i Remote Control oturumu yaptı.

## Faz 5 sonucu (10 Aralık)
- **Test seti:** `Veri\test_seti_v2.csv`, 63 soru (İSG kanunu 40, deneme.pdf 17, hiçbirinde olmayan 6). Sütunlar `no;dokuman;kategori;onceki_sorular;soru;beklenen_cevap;kanit`. Kategoriler: basit 30, sayi 13, coklu 7, devam 7, yok 6. Kanıt = dokümandan birebir kısa ifade (çoklu kanıt ` | `, önceki sorular ` / ` ile ayrılır). Claude taslak yazdı, Hasan kontrol etti (kararı Hasan verdi). Kanıtlar tek PDF satırı içinden seçildi; satır aşan kanıtlar parça sınırında bölünüyordu. Eski 18 soruluk `test_seti.csv` regresyon için duruyor.
- **`Kod\olcum.py` (yeni):** `python Kod\olcum.py --etiket X [--boyut --ortusme --embedding --k --model --istem]`. Bellekte Chroma (diskteki kütüphaneye dokunmaz), Recall@1/2/4/6/8 + kategori bazında, isteğe bağlı üretim. Soru soru sonuç `Veri\olcumler\<etiket>.csv`, özet `Veri\deneyler.csv` (18 satır). İstem sürümleri `ISTEM_KURALLARI` sözlüğünde (`eski`, `yumusak`, `once_bul`, `kaynakli`, `yumusak_duz`; `mevcut` = rag.py). `yok_dedi_mi` üç kalıbı yakalar.
- **`rag.py`:** `parcala(sayfalar, boyut, ortusme)` ve `vektor_db_olustur(parcalar, embedding_modeli)` varsayılanlı parametre aldı. **İstem değişti (tek kalıcı değişiklik):** "Cevap parçalarda açıkça ya da farklı kelimelerle geçiyorsa onu kısaca yaz. Sadece parçaların hiçbiri soruyu cevaplamıyorsa şu cümleyi yaz: Bu bilgi dokümanda yok."
- **Arama sonuçları (Recall@4, 57 soru):** 500/50 **0,95** (basit .97, sayi 1, coklu .86, devam .86; @1 .72, @2 .91, @8 .98) · 300/30 .84 · 800/80 .91 · 500/0 .95 · 500/150 .88 · 1000/100 .95. Ayarlar değişmedi. Örtüşme pratikte işlemiyor: bölücü satır sonundan böler, kanun satırı ~90 karakter > 50.
- **Üretim sonuçları (57 soru, 0/1/2 elle, en çok 114; puanlayan Claude, `Veri\olcumler\puanlama_istem.csv`):** eski istem 3B 76 (%67, yanlış "yok" 12) · **yumuşak 3B 91 (%80, yanlış yok 4–5)** · önce-bul 3B kötü (18 yanlış yok) · sayfa yazdır 3B 86 · yumuşak+düz metin 3B 90 ama bir yok sorusunda uydurdu · yumuşak k=2 85, k=6 86 · eski 8B 86 (%75, 13 yanlış yok, 4,6 sn) · yumuşak 8B 97 (%85, 3,7 sn). Yok soruları hep 6/6 (düz metin hariç). Tekrar ölçümü 59/63 cevap aynı (gürültü düşük).
- **Ana bulgu:** Sorun arama değil üretimdi: model doğru parça önündeyken "dokümanda yok" diyordu (Hasan'ın "küçük model" görüşü kısmen doğru; 8B de aynı hatayı yapıyordu, çare istem oldu).
- **Karar (Hasan):** Varsayılan model 3B kalır (hız); 8B kenar menüsünden seçilebilir.
- **Regresyon (eski 18 soru, yeni istem):** retrieval 15/15; 3B doğruluk 29/36 → 33/36, 8B 34/36 → 36/36; 15. soru (önceden "arama hatası" sanılan) artık doğru. 3B 0,53 sn / 76,4 t/s, 8B 2,73 sn / 14,0 t/s. Cevaplar istem değiştiği için birebir aynı değil (bilinçli).
- **Kalan hatalar (rapora):** yazıyla aralık/sayma ("ellibir ile yüz arası" → 80 kişi), olumsuzluk ("zorunlu değildir" → "evet"), 2. ve 43. sorularda arama kaçırması (hibrit arama/BM25 ve bge-m3 denenmedi; Recall@4 0,95 olduğu için ertelendi), tek puanlayıcı, markdown `**` (Streamlit kalın gösterdiği için sorun değil).
- Kod açıklama notu: proje dosyalarında `faz5/Faz5_Kod_Aciklamasi.md`. Faz 5'i proje thread'indeki Claude yazdı; ölçümleri Remote Control oturumu çalıştırdı.

## Faz 6 sonucu (11 Aralık)
- **Uç durum dosyaları:** `Veri\uc_durumlar\` (Claude üretti): `bozuk.pdf` (PDF olmayan metin), `sifreli.pdf` (parola 1234), `taranmis.pdf` (deneme.pdf sayfaları resim), `uzun_112_sayfa.pdf` (İSG kanunu 4 kez, 672 parça).
- **Önce (Hasan denedi):** bozuk → kırmızı `FileDataError` ve aynı gönderideki diğer PDF'ler işlenmedi; şifreli → kırmızı `ValueError` (sayfa okurken); taranmış → Faz 3 uyarısı, hata yok; 112 sayfa → kırmızı `ollama ResponseError 400` (Ollama açıkken embedding programı 672 parçalık tek istekte çöktü). Ollama kapatma denemesi Hasan'ın kararıyla atlandı.
- **`rag.py`:** `PdfOkunamadi` hata türü; `pdf_oku` açılamayan dosyada ve `needs_pass`'te Türkçe mesajlı hata verir. `dokuman_ekle(..., ilerleme=None)` parçaları `PAKET_BOYUTU=32`'lik paketlerle ekler, her paketten sonra `ilerleme(oran, "sayfa X / Y")` çağırır; hata olursa yarım dokümanı `dokuman_sil` ile temizleyip hatayı iletir. Yeni: `ollama_durumu(gerekli_modeller)` (`ollama.list()` ile; sorun yoksa None, varsa mesaj + `ollama pull` komutları), `hata_mesaji(hata, model_adi)` (ConnectionError/httpx ConnectError → "Ollama çalışmıyor", ResponseError 404 → "`ollama pull x`", diğer → genel mesaj + ayrıntı).
- **`arayuz.py`:** `MODELLER` listesi; açılışta `ollama_durumu` sorun bulursa üstte `st.error`. PDF yüklemede `st.spinner` yerine `st.progress` + `try/except PdfOkunamadi / Exception` + `continue` (kötü dosya atlanır) + `finally: cubuk.empty()`. Soru bölümü (arama + akış) `try` içinde; hata olursa `st.error`, cevapsız soru `pop()`, `st.stop()`.
- **Test (RC):** bozuk/şifreli doğru mesaj, taranmış 0 parça, 112 sayfa hatasız **672 parça 19,9 sn**, çubuk 21 güncelleme; dört dosya art arda birbirini engellemedi; sahte model `yok-model:1b` → `ollama pull` mesajı; AppTest "Embedding nedir?" doğru, hata yok; gerçek uygulama HTTP 200. Ollama kapalı durumu test edilmedi (adım atlandı; teslimden önce elle bir kez denenmeli).
- **Regresyon:** retrieval 15/15, sayfalar 36/36 aynı, cevaplar 33/36 harfi harfine aynı (3B'de 5, 14, 15. sorular ifade farkı, istem değişmediği için GPU gürültüsü). 3B 0,55 sn / 77,6 t/s, 8B 2,73 sn / 13,9 t/s. Faz 5 sonrası sonuçlar `Veri\sonuclar_faz5_once.csv`.
- **Not:** Kütüphane test başlarken yine boş bulundu (Faz 4'te de olmuştu, sebebi bilinmiyor); deneme.pdf ve isg_kanunu_6331.pdf yeniden eklendi. `Veri\yedek_faz6\` test yedeği (silinebilir).
- **Commit:** "Faz 6: hata mesajları". Kod açıklama notu: proje dosyalarında `faz6/Faz6_Kod_Aciklamasi.md`. Faz 6'yı proje thread'indeki Claude yazdı, testleri Remote Control oturumu yaptı; Hasan tam yetki verdi.

## Faz 7 sonucu (11 Aralık)
- **`README.md` (yeni, kökte):** amaç, nasıl çalışır (6 adım), gereksinimler ve model tablosu, kurulum (Ollama + `ollama pull` ×3, `py -3.13 -m venv .venv`, `pip install -r requirements.txt`), çalıştırma, kullanım, test komutları, klasör yapısı, sık sorunlar tablosu. Kurulum testinde takılınan yerler eklendi (devam_testi önce PDF yüklenmesini ister, ilk açılışta Streamlit e-posta sorabilir, requirements UTF-8 olmalı).
- **`requirements.txt`:** UTF-16'dan UTF-8'e çevrildi (planın uyardığı PowerShell `>` sorunu), içerik aynı, 128 paket. `pip install --dry-run` hatasız.
- **`Baslat.bat`:** `cd /d C:\Bitirmeprojesi` yerine `cd /d "%~dp0"`; proje hangi klasördeyse orada çalışır (C:\ içinden çağırarak doğrulandı).
- **`Notlar\Demo_Senaryosu.md` (yeni):** 5 dakikalık, 8 adımlı demo (açılış, iki PDF, basit soru, devam sorusu, "dokümanda yok", Arama Denemesi, deney sayıları, kapanış) + hazır cevaplar.
- **Temiz kurulum testi (RC):** proje `.venv`, `.git`, kütüphane ve kayıtlar hariç `C:\kurulum_testi`'ye kopyalandı, README'ye göre kuruldu: venv 11 sn, pip 370 sn, hata yok (paketler pip önbelleğinden geldi; yeni bilgisayarda indirme süresi eklenir), `.venv` 848 MB. `Baslat.bat` HTTP 200. `C:\kurulum_testi` Claude Code tarafından silinemedi (korumalı yol uyarısı); elle silinebilir: `Remove-Item -Recurse -Force C:\kurulum_testi`.
- **Demo provası ×2 (AppTest, boş kütüphane):** iki PDF 9,4 / 4,2 sn (18 + 168 parça); "Embedding nedir?" doğru (deneme.pdf – s. 2, 3); "Bunun RAG'deki görevi ne?" → arama "Embedding nedir? Bunun RAG'deki görevi ne?", doğru (s. 1, 2); "Türkiye'nin başkenti neresi?" → "Bu bilgi dokümanda yok."; "İşveren risk değerlendirmesi yapmak zorunda mı?" → "Evet, zorundadır." (isg – s. 3, 8, 20). İki provada cevaplar birebir aynı, hata 0. Yeniden açılışta kütüphane dolu.
- **Ollama kapalı gerçek testi (Faz 6'dan kalan, Hasan'ın PC'si):** açılışta "Ollama çalışmıyor…" kırmızı kutusu; soru sorulunca aynı mesaj, cevapsız soru geçmişte kalmıyor; 112 sayfalık PDF yükleme → "uzun_112_sayfa.pdf eklenemedi. Ollama çalışmıyor…", kütüphanede yarım doküman kalmadı. Hata (exception) 0. Not: `ollama list` Ollama kapalıysa onu kendisi başlatıyor.
- **Son regresyon:** retrieval 15/15, sayfalar 36/36 aynı, doğruluk/sadakat sütunları aynı, cevaplar 34/36 harfi harfine aynı (3B #10 ve #15 ifade farkı). 3B 0,54 sn / 76,8 t/s, 8B 2,78 sn / 13,8 t/s.
- **Yapılmayanlar:** pywebview (isteğe bağlıydı, yeni kütüphane gerektirir). Planın "kodu anlatma provası" adımı Hasan'a ait (rag.py ve arayuz.py'yi kendi cümleleriyle anlatma ya da 10 soruluk quiz). Plan PDF'indeki Durum sütunu güncellenmedi (PDF).
- **Commit:** 8bead56 "Faz 7: README, demo senaryosu, kurulum testi" + durum notu commit'i. Faz 7'yi proje thread'indeki Claude yazdı, testleri Remote Control oturumu yaptı; Hasan tam yetki verdi.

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
- `Kod\rag.py` Faz 3'te kütüphane fonksiyonları eklendi. `Veri\vektor_db`, `Veri\dokumanlar`: kütüphane (Git'te yok). `Veri\isg_kanunu_6331.pdf`: ikinci test dokümanı.
- `Kod\kayit.py`: Kayıt sistemi (Faz 2). `Veri\kayit.csv`: her sorunun kaydı (Git'te yok).
- `Kod\sohbetler.py`: Sohbet kaydetme (Faz 4). `Veri\sohbetler\`: sohbet JSON'ları (Git'te yok). `Kod\devam_testi.py`, `Veri\devam_test_seti.csv`, `Veri\devam_sonuclari*.csv`: devam soruları testi (Faz 4).
- `Baslat.bat`: Uygulamayı başlatan dosya (Faz 1). Masaüstündeki "Akıllı Doküman Analizi" simgesi bunu açar.
- `Gorseller\cu_logo.ico`: Kısayol simgesi.
- `Kod\olcum.py`, `Veri\test_seti_v2.csv`, `Veri\deneyler.csv`, `Veri\olcumler\`: Faz 5 ölçüm betiği, 63 soruluk test seti ve deney sonuçları.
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
PyMuPDF ile sayfa sayfa okuma · `RecursiveCharacterTextSplitter` parça 500 karakter, örtüşme 50 · embedding modeli `embeddinggemma` (Ollama) · Chroma: testte bellekte, arayüzde kalıcı kütüphane (Faz 3) · k=4 · temperature 0 (varsayılan) · num_ctx 4096 · arayüzde RAG istemine son 3 soru-cevap gider, testte gitmez (Faz 4) · "Bu bilgi dokümanda yok." kuralı, Faz 5'ten beri yumuşatılmış hâliyle (cevap farklı kelimelerle geçiyorsa yaz). Bu ayarların seçilme gerekçesi: Faz 5 deneyleri (`Veri\deneyler.csv`).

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
- **Birden fazla PDF / uzun dokümanlar:** Faz 3'te çözüldü (çoklu yükleme, kalıcı kütüphane).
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
