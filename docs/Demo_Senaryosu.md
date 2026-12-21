# Demo senaryosu v2.3 (yaklaşık 8,5 dakika)

Sunumun iskeleti. Her adımda **ne yapacağın** ve **ne söyleyeceğin** yazıyor. Süreler yaklaşık. v1 senaryosu: `docs/archive/v1/Demo_Senaryosu.md`.

## Hazırlık (sunumdan önce, 5 dakika)

- Ollama açık olsun (saat yanında lama simgesi). `ollama --version` çıktısını not et. Ollama'nın ayarlarında otomatik güncelleme seçeneği varsa demo gününe kadar kapat. Ollama kendini güncelleyince ölçüm sayıları az da olsa değişebilir (RESULTS, R14).
- Masaüstündeki **Akıllı Doküman Analizi** kısayoluyla uygulamayı aç ve ~20 sn bekle: 3B ve embedding modeli açılışta kendiliğinden belleğe yüklenir (modeller ekranında "Isınıyor…"). Sonra ilk soru da yarım saniyede başlar.
- Kütüphaneyi canlı yükleme gösterecek şekilde hazırla: iki dokümanı **Dokümanlar** sayfasından sil, ya da zaman kısaysa yüklü bırak ve 2. adımı anlatarak geç.
- Internet Download Manager kuruluysa PDF önizlemesi yine çalışır (PDF tarayıcı içinden yüklenir). Yine de IDM'de Seçenekler → Dosya türleri → "Şu sitelerden otomatik indirme başlatma" listesine `127.0.0.1` eklemek güvenlidir.
- Test PDF'leri: `eval\datasets\documents\deneme.pdf` ve `isg_kanunu_6331.pdf`. Masaüstüne kopyala.
- Çok biçim için (7b): taranmış PDF `eval\datasets\edge_cases\taranmis.pdf`, kendi hazırladığın kısa bir Word (.docx) ve bir PowerPoint (.pptx). **Dokümanlar** sayfasında "OCR kurulu değil" uyarısı **olmamalı** (yoksa `scripts\setup-ocr.ps1`).
- `isg_kanunu_6331.pdf` (28 sayfa) yüklenince analizi arka planda kendiliğinden yazılır (~1 dk). Sunumdan önce Dokümanlar → Analiz sekmesinde raporun hazır olduğunu kontrol et; değilse **Analizi oluştur**.
- Arkada açık dursun: `docs\RESULTS.md` (VS Code önizleme) ve rapor.
- BİLGE gösterilecekse `.env`'deki yolların doğru olduğunu kontrol et. Kenar menüsünde BİLGE "kurulu değil" yazmamalı.
- Model değiştirmek zaman alır: ekran kartına aynı anda tek model sığdığı için 3B'den 8B'ye ilk geçişte cevap ~20 sn sonra başlar (teknik provada ölçüldü). 6. adımı bu bekleme sırasında anlatacak şekilde planla.

## 1. Açılış (0:00–0:30)

**Yap:** Masaüstü kısayoluna çift tıkla. Siyah pencerede "Hazır" yazısını ve açılan tarayıcıyı göster.
**Söyle:** "Sistem tamamen bu bilgisayarda çalışıyor; internet ya da ücretli bir servis yok. Arka uç FastAPI, arayüz React. Tek tıkla 6 saniyede açılıyor."

## 2. İki PDF yükleme (0:30–1:15)

**Yap:** Boş sohbet ekranındaki bırakma alanına (ya da pencerenin herhangi bir yerine) iki PDF'i birlikte bırak. Dosya başına ilerleme çubuklarını göster. Bitince yazı kutusunun üstünde iki doküman **çip** olarak seçili gelir; kenar menüsündeki kütüphanede "4 sayfa" ve "28 sayfa" bilgisini göster.
**Söyle:** "PDF sayfa sayfa okunuyor, 500 karakterlik parçalara bölünüyor. Her parça embedding modeliyle bir sayı dizisine çevrilip vektör veritabanına yazılıyor. Bu iş arka planda yürüyor, ilerleme canlı geliyor. Tekrar eden sayfalar bir kez işlendiği için 112 sayfalık bir dosya 4 saniyede hazır. Hangi dokümanla konuşacağımı yalnız buradaki çiplerden seçiyorum."

## 3. Kaynaklı cevap (1:15–2:15)

**Yap:** İki doküman çip olarak seçiliyken "İşveren risk değerlendirmesi yapmak zorunda mı?" diye sor. Önce "aranıyor → 4 parça bulundu → yazıyor" adımlarını, sonra cevabın kelime kelime aktığını göster. Cevabın altındaki tek satırlık kanıt alanını göster: **Değerlendirme** kapsülü (modelin dayandığı hüküm), **kaynak** kapsülü (alıntı kartları, skorlar, modele giden öbür parçalar) ve **model · süre** yazısı (ilk token, arama metni). Bir kaynağa ya da metindeki `[1]` atfına tıkla: sağda **kaynak paneli** açılır, üstte alıntılanan parça, altta PDF'in o sayfası. ←/→ ile öbür kaynaklara geç, Esc ile kapat.
**Söyle:** "Soru da vektöre çevriliyor, en yakın 4 parça bulunuyor ve modele yalnız bu parçalar veriliyor. Hangi dosyanın hangi sayfasının kullanıldığı her cevabın altında; tıklayınca uygulamadan çıkmadan PDF'in o sayfası açılıyor. Yani cevap kontrol edilebilir."

## 4. Devam sorusu (2:15–2:45)

**Yap:** Hemen ardından "Peki bunu yapmayan işverenin cezası ne?" diye sor.
**Söyle:** "'Bunu' kelimesi tek başına anlamsız. Sistem bağlantı kelimesini görünce aramayı önceki soruyla birleştiriyor, modele de son 3 soru-cevabı veriyor. 10 devam sorusunun 9'unda doğru parça geldi; konu değiştiren kontrol sorularında yanlış birleştirme yapmadı."

## 5. Dokümanda olmayan soru (2:45–3:15)

**Yap:** "Kıdem tazminatı nasıl hesaplanır?" ya da "Türkiye'nin başkenti neresi?" diye sor.
**Söyle:** "Model bunu genel bilgiden bilebilir, ama dokümanda olmadığı için 'Bu bilgi dokümanda yok.' diyor. Amaç dokümana sadık kalmak, uydurmamak. 3B ve 8B modeller 6 'yok' sorusunun 6'sında doğru davrandı."

## 6. Model değiştirme (3:15–4:00)

**Yap:** Kenar menüsünden **Ministral 8B**'yi seç ve 3. adımdaki soruyu tekrar sor; model yüklenirken (~20 sn) aşağıdakini anlat. Zaman ve kurulum varsa **BİLGE 9B**'yi seç; "BİLGE yükleniyor" durumunu göster. BİLGE cevabın içine `[1]` gibi atıf numarası yazar; numaraya tıklanınca da kaynak açılır.
**Söyle:** "Üç model var: 3B hızlı, 8B daha doğru, BİLGE Türkçe odaklı bir Base model. Ekran kartında 6 GB bellek var; aynı anda tek büyük model sığıyor. Bu yüzden model değişince öbürü bellekten boşaltılıyor. BİLGE'nin sohbet şablonu yok; ona örnekli bir tamamlama metni veriyorum."

## 7. İçini gösterme: Dokümanlar ve Laboratuvar (4:00–5:15)

**Yap:** **Dokümanlar**: küçük resimli kartları ve "Analiz hazır" rozetini göster. `isg_kanunu_6331.pdf` kartını aç: geniş ekranda solda önizleme, sağda Analiz · Metin · Parçalar; parçalarda bir kelime ara. Sonra **Laboratuvar** → **Arama denemesi**: "Embedding nedir?" yaz; yöntemler yan yana sütunlarda, aynı parça aynı renkte. **İstem** sekmesinde modele giden metni, **Ölçümler** sekmesinde kalite ve hız kapılarının kartlarını ve deneylerin Recall grafiğini göster. İstersen `Ctrl+K` ile komut paletini açıp bir dokümanın adını yazarak oraya atla.
**Söyle:** "Cevabın kalitesi önce doğru parçanın bulunmasına bağlı. Laboratuvar aramanın ne getirdiğini ve modele tam olarak ne gittiğini gösteriyor. Her ayar değişikliğini önce ölçtüm: 40'tan fazla deney bu panoda. Bir değişiklik ancak ölçüm kapısını geçerse varsayılan oluyor; örneğin hibrit arama ve başka embedding modelleri parça bulmada bir yerde iyiydi ama başka bir yerde cevap puanını ya da 'yok' doğruluğunu düşürdü, o yüzden varsayılan yapmadım."

## 7b. Her biçim ve doküman analizi (5:15–6:45)

**Yap:** **Dokümanlar** sayfasında taranmış PDF'i, Word'ü ve PowerPoint'i birlikte bırak. Taranmış PDF'in satırında "OCR" simgesini, sunumda "2 slayt" yazdığını göster. Sunumun ayrıntısında önizlemeyi ve **Orijinali indir**'i göster. Sonra `isg_kanunu_6331.pdf` → **Analiz** sekmesi: yüklemeden sonra kendiliğinden yazılmış raporu bölüm kartlarıyla göster, bir `(s. N)` atfına tıkla, soldaki önizleme o sayfaya gider; **Raporu indir**'i göster. Sohbete dön, kapsamda bir doküman seçiliyken "Bu dokümanı özetle" yaz. Son olarak yazı kutusunda **Yorumlu** modu açıp 3. adımdaki soruyu tekrar sor; cevabın altındaki **Değerlendirme**'yi göster.
**Söyle:** "Her dosya önce ortak bir biçime, sayfalı metin ve önizleme PDF'ine çevriliyor; atıflar bu önizlemenin sayfalarını gösteriyor. Metni olmayan sayfaları OCR okuyor, yan taranmış sayfayı kendisi döndürüyor. Word'de tablolar, PowerPoint'te slayt ve grafik verileri, Excel'de her satır sütun adlarıyla okunuyor. Özet sorusu 4 parçayla cevaplanamaz; bu yüzden doküman analizi dokümanın tamamını bölüm bölüm okuyup sayfa atıflı bir rapor yazıyor ve saklıyor. Yorumlu modda cevap yine kaynaklı, yorum ayrı bir başlıkta; böylece hangisinin dokümandan, hangisinin modelin yorumu olduğu karışmıyor."

## 8. Sonuçlar (6:45–8:00)

**Yap:** `docs\RESULTS.md` tablosunu göster.
**Söyle (sayılar):**
- 63 soruluk test setinde doğru parça ilk 4 içinde: **0,95** (v1 ile aynı).
- Cevap puanı (114 üzerinden): 3B **90**, 8B **98**, BİLGE **65**. v1: 91 ve 97. Puanları 8B model hakem olarak verdi; elle puanlamayla uyumu ölçüldü (κ 0,73).
- İlk kelime: 3B **0,5 sn**, 8B **0,9 sn**, BİLGE **2 sn**.
- 112 sayfalık PDF: v1 **19,9 sn** → v2.1 **13,5 sn** → v2.2 **3,9 sn** (tekrar eden sayfalar bir kez işleniyor). Açılıştan sonra ilk soru 9 sn → **0,7 sn**.
- Yorumlu mod: "yok" sorularında 8B **6/6**, 3B **5/6**; atıfların **%98,8–100**'ü geçerli. 112 sayfanın analizi 3B ile ~5 dk'dan **2 dk**'ya indi; 30 sayfaya kadar olan dokümanlarda yüklemeden sonra kendiliğinden hazır.
- Word, PowerPoint, Excel ve taranmış PDF için ayrı bir 35 soruluk set: 3B **59/62**, 8B **62/62**.
- 369 backend ve 68 arayüz testi.

## 9. Kapanış (8:00–8:30)

**Söyle:** "Hata durumları da ele alındı: Ollama kapalıysa, model eksikse, PDF şifreli, bozuk ya da taranmışsa uygulama çökmeden Türkçe mesaj veriyor. Bağlantı koparsa soru ve yarım cevap kaybolmuyor. Sınırlar: OCR'ın doğruluğu tarama kalitesine bağlı ve el yazısını okumuyor; analiz ve değerlendirme modelin yorumu, atıflı sayfalardan kontrol edilmeli; test sorularını dokümanları bilerek biz yazdık, BİLGE bir 'yok' sorusunda genel bilgiyle cevap verdi."

## Soru gelirse hazır cevaplar

- **Neden yerel model?** Gizlilik (doküman dışarı çıkmıyor), ücretsiz, internetsiz.
- **Neden varsayılan 3B?** 6 GB ekran kartına rahat sığıyor, ilk kelime yarım saniyede geliyor. Puanı 8B'ye yakın.
- **Halüsinasyonu nasıl önlüyorsun?** Model yalnız getirilen parçaları görüyor, istem "parçalarda yoksa 'yok' de" diyor, kullanılan parçalar her cevabın altında gösteriliyor. "Yok" soruları her değişiklikte ölçülüyor. Cevaba `[1]` atıfları yazdıran istemler puanı artırdı ama "yok" sorularında uydurdu (6'da 2); o yüzden kabul edilmedi ve 3B/8B atıf numarası yazmıyor.
- **Recall@1 neden v1'de 0,72, şimdi 0,70?** Ollama ölçümler arasında kendini güncelledi (0.40.21 → 0.40.22). Eski v1 kodunu yeni sürümde çalıştırdım: o da 0,70 verdi ve 57 sorunun hepsinde v2 ile aynı sıralamayı üretti. Yani fark koddan değil, embedding'i hesaplayan programdan geliyor (`eval/results/f8_v1_ayni_ortam.md`).
- **Neden v1'i yeniden yazdın?** Streamlit her etkileşimde sayfayı baştan çalıştırıyordu; veriler JSON/CSV dosyalarındaydı; ölçüm betikleri uygulamanın kodunu değil kopyasını kullanıyordu; test yoktu. v2'de katmanlı bir backend, SQLite, akışlı cevap, 3 model ve testler var.
- **BİLGE nedir?** TÜBİTAK BİLGEM'in `bilge-community-1.0` lisansıyla yayımladığı, Türkçe için eğitilmiş 9 milyar parametreli açık bir Base model. Ben topluluğun hazırladığı resmî olmayan bir GGUF sürümünü kullandım; bu, projenin TÜBİTAK tarafından onaylandığı anlamına gelmez. Özel bir tokenizer kullandığı için Ollama tanımıyor; özel derlenmiş llama.cpp sunucusuyla çalışıyor. "Bilge ile geliştirilmiştir" atfı arayüzde var.

## Prova kontrol listesi (F9.5, iki prova)

Her provada işaretle. Erişilebilirlik maddeleri `docs/accessibility-faz8.md` sonundaki listedir (PLAN K-26).

**2026-12-12:** Hasan provaları kendi cihazında yaptı ve onayladı. Provada çıkan bulgular (PDF önizlemesi, arayüz cilası, sohbet menüsü) düzeltildi; ayrıntılar `docs/ILERLEME.md` günlüğünde.

- [x] 1–9. adımlar hatasız, süreler yukarıdakine yakın
- [x] Atıf tıklanınca doğru sayfa açılıyor
- [x] Durdur, Yeniden üret, Kopyala çalışıyor
- [x] Ollama kapalıyken uygulama Türkçe uyarı veriyor; açılınca düzeliyor
- [x] Klavye turu: Tab / Shift+Tab / Escape; menüler ve iletişim kutuları kapanınca odak geri dönüyor
- [x] Ekran okuyucu (Ctrl+Win+Enter) akan cevabı okuyor
- [x] Cam yüzeylerde metin her durumda okunaklı; %200 yakınlaştırmada yatay kaydırma yok; dar pencerede çekmece çalışıyor
- [x] Üst çubuk (T1–T8) ve kenar menüsü (S1–S8) maddeleri PLAN §6.3–§6.4'e göre denendi

### v2.3 için yeni maddeler (Faz 12; kullanıcı provada işaretler)

- [ ] Kaynak paneli: `[n]` atfı ve kaynak kartı sağdaki paneli açıyor; ←/→ geçiş, Esc kapatma, odak sohbete dönüyor
- [ ] Kapsam yalnız yazı kutusundaki çiplerle seçiliyor; × çipi kaldırıyor; kenar menüsü satırı dokümanı açıyor
- [ ] Boş sohbet: dosya pencerenin her yerine bırakılabiliyor; ekran kaymıyor, yalnız karşılama yazısı ve yazı kutusu var
- [ ] Dokümanlar: küçük resimler, "Analiz hazır" rozeti, "Sohbete başla"; geniş ekranda bölünmüş ayrıntı
- [ ] Laboratuvar: üç alt sekme, ölçüm panosu ve grafik koyu ve açık temada okunaklı
- [ ] `Ctrl+K` paleti klavyeyle açılıp kapanıyor; cevap modu ←/→ ile değişiyor; ekran okuyucu uyarıları (Banner) okuyor
