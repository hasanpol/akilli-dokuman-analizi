# Demo senaryosu (yaklaşık 9 dakika)

Sunumun iskeleti. Her adımda **ne yapacağın** ve **ne söyleyeceğin** yazıyor. PDF, Excel ve model değiştirme adımlarındaki sorular 25 Aralık 2026'da uygulamada denendi; cevaplar ve süreler o denemeden. Mevzuat sorusunun süresi aynı günkü test koşusundan.

## Hazırlık (sunumdan önce, 10 dakika)

- Ollama açık olsun (saat yanında lama simgesi). Otomatik güncellemesi varsa demo gününe kadar kapat; güncelleme ölçümleri az da olsa değiştirebilir.
- Uygulamayı masaüstü kısayoluyla aç, 20 sn bekle ve **bir deneme sorusu sor.** Açılıştan sonraki ilk cevap 25 sn'yi bulabilir; sonrakiler 6–12 sn sürer. Deneme sohbetini sil.
- Masaüstüne kopyala: `eval\datasets\documents\` içinden `deneme.pdf`, `isg_kanunu_6331.pdf`, `satis_raporu.xlsx`, `sulama_projesi.pptx`, `taranmis_genelge.pdf`.
- Bu dosyalar kütüphanede varsa canlı yükleme için **Dokümanlar** sayfasından sil. Mevzuat belgeleri kütüphanede kalsın (4. adım).
- `isg_kanunu_6331.pdf` dosyasının analizi yüklemeden sonra arka planda yazılır, ama sırada başka belge varsa gecikir. 7. adımda beklememek için raporu önceden hazırlayıp dosyayı yüklü bırakabilirsin; o zaman 2. adımda yalnız `deneme.pdf`'i yükle ve ikisini birlikte seç.
- **Dokümanlar** sayfasında "OCR kurulu değil" uyarısı olmamalı (varsa `scripts\setup-ocr.ps1`).
- Kenar menüsü → **Ayarlar**: model Ministral 8B seçili olsun. BİLGE gösterilecekse "kurulu değil" yazmamalı.

## 1. Açılış (0:00–0:30)

**Yap:** Uygulamayı göster; istersen siyah penceredeki "Hazır" yazısını da.
**Söyle:** "Sistem tamamen bu bilgisayarda çalışıyor; internet ya da ücretli bir servis yok. Belgeler dışarı çıkmıyor. Arka uç FastAPI, arayüz React."

## 2. Belge yükleme (0:30–1:15)

**Yap:** `deneme.pdf` ve `isg_kanunu_6331.pdf` dosyalarını boş sohbete birlikte bırak. Dosya başına ilerlemeyi göster (ikisi ~10 sn). Bitince yazı kutusunun üstünde seçili gelirler.
**Söyle:** "Her dosya sayfalı metne çevriliyor ve madde sınırlarından parçalara bölünüyor. Her parça, anlamını temsil eden bir sayı dizisine çevrilip veritabanına yazılıyor."

## 3. Kaynaklı cevap ve devam sorusu (1:15–2:45)

**Yap:** Yalnız bu iki belge seçiliyken sor: "İşveren risk değerlendirmesi yapmak zorunda mı?" (~10 sn). Beklerken ekrandaki aşamaları göster: "Belgeler aranıyor…", "İlgili hükümler çıkarılıyor…", "Şartlar değerlendiriliyor…". Cevaptaki bir `[n]` numarasına tıkla: sağda alıntı ve PDF'in o sayfası açılır. **Değerlendirme** kapsülünü açıp modelin dayandığı hükmü göster.
**Söyle:** "Model önce dayandığı hükmü alıntılıyor, sonra şartları karşılaştırıyor, cevabı en son yazıyor. Program alıntının kaynakta gerçekten geçip geçmediğini ve yapılan hesabı denetliyor. Kullanıcı da kaynağı tek tıkla kontrol edebiliyor."

**Yap:** Ardından sor: "Peki bunu yapmayan işverenin cezası ne?" (3.000 TL, devam ederse her ay 4.500 TL.)
**Söyle:** "'Bunu' kelimesi tek başına anlamsız. Önceki sorular da aramaya katıldığı için doğru madde bulunuyor."

## 4. Üniversite mevzuatı (2:45–3:30)

**Yap:** Yeni sohbet aç (bütün belgelerle açılır) ve sor: "Kısmi zamanlı öğrenci olarak haftada en fazla kaç saat çalışabilirim?" (Haftada en fazla 15 saat, ~7 sn.)
**Söyle:** "Kütüphanede üniversitemizin 53 mevzuat belgesi var. Önce hem anlamla hem kelimeyle geniş bir arama yapılıyor, sonra küçük bir model adayları soruya göre yeniden sıralıyor. Doğru yönergenin doğru maddesi böyle bulunuyor."

## 5. Belgede olmayan soru (3:30–4:00)

**Yap:** `deneme.pdf` ile `isg_kanunu_6331.pdf` seçili bir sohbette sor: "Türkiye'nin başkenti neresi?" (~6 sn.)
**Söyle:** "Model bunu genel bilgisinden biliyor, ama belgede olmadığı için 'Bu bilgi dokümanda yok.' diyor. Amaç uydurmamak."

## 6. Excel'den hesap (4:00–5:00)

**Yap:** `satis_raporu.xlsx`, `sulama_projesi.pptx` ve `taranmis_genelge.pdf` dosyalarını yükle (~5 sn). Yalnız Excel seçiliyken sor: "Mart ayında toplam satış tutarı ne kadar?" (4.175.000 TL, ~3 sn.) Cevabın altındaki "Hesap: …" satırını göster.
**Söyle:** "Dil modeli çok satırda güvenilir hesap yapamaz. Bu yüzden model yalnız hangi işlemin gerektiğini seçiyor, hesabı veritabanı bütün satırlar üzerinden yapıyor. Kullanılan koşul cevabın altında yazıyor."

## 7. Dokümanlar ve analiz (5:00–6:15)

**Yap:** **Dokümanlar** sayfasında taranmış PDF'i ve sunumu göster. `isg_kanunu_6331.pdf` → **Analiz**: hazır raporu göster, bir `(s. N)` atfına tıkla, önizleme o sayfaya gitsin.
**Söyle:** "Metni olmayan sayfaları OCR okuyor. Özet sorusu birkaç parçayla cevaplanamaz; bu yüzden analiz belgenin tamamını bölüm bölüm okuyup sayfa atıflı bir rapor yazıyor."

## 8. Laboratuvar ve modeller (6:15–7:30)

**Yap:** **Laboratuvar** → **Arama denemesi**: "Embedding nedir?" yaz, yöntemlerin sıralarını göster. **İstem** sekmesinde modele giden metni göster. Zaman varsa Ayarlar'dan **BİLGE 9B**'yi seçip 3. adımdaki ilk soruyu sor (~8 sn).
**Söyle:** "Burada aramanın ne getirdiği ve modele tam olarak ne gittiği görülüyor. Üç model var: 8B en doğrusu, 3B hızlı seçenek, BİLGE ise Türkçe odaklı bir karşılaştırma modeli. Ekran kartı belleği 6 GB olduğu için aynı anda tek büyük model çalışıyor."

> 8B'ye geri dönünce ilk cevap ~23 sn sürer. Model değiştirmeyi bu yüzden sorulu adımların sonuna bırak.

## 9. Sonuçlar ve kapanış (7:30–9:00)

**Yap:** README'deki sonuç tablosunu göster.
**Söyle (sayılar):**

- Üniversite mevzuatından 115 soruda ortalama puan, temel yapılandırmada **36,4**, son hâlde **71,1**.
- 63 soruluk sette doğru parçayı ilk sırada bulma oranı **0,70'ten 0,95'e** çıktı.
- Aynı sette 8B **111/114**, 3B **101/114**, BİLGE **71/114** aldı.

**Söyle (sınırlar):** "Mevzuat testinde yaklaşık beş cevaptan biri yanlış bilgi içeriyor. Kaybın çoğu aramadan değil, modelin metni yanlış yorumlamasından geliyor. Bu yüzden her cevapta kaynağı göstermek önemli."

## Demoda sorma

| Soru | Neden |
|---|---|
| "Kıdem tazminatı nasıl hesaplanır?" | İSG kanunundaki başka bir tazminat hükmüne takılıyor, net "yok" demiyor |
| "Toplam satış tutarı en yüksek bölge hangisi?" | Bölge toplamı yerine tek satırdaki en yüksek satışı veriyor |
| Önceden denemediğin sayı ve hesap soruları | Yanlış yorumlayabilir; jüri sorarsa alıntıyı birlikte kontrol et |

## Soru gelirse hazır cevaplar

- **Neden yerel model?** Belgeler dışarı çıkmıyor, ücretsiz ve internetsiz çalışıyor.
- **Neden varsayılan 8B?** Aynı sette 111 puan aldı, 3B 101. Sıkıştırılmış sürümü 6 GB ekran kartına bütünüyle sığıyor. Daha hızlı cevap isteyen 3B'yi seçebilir.
- **Cevap neden 10 saniye sürüyor?** Model cevaptan önce hükmü ve değerlendirmesini yazıyor. Doğruluk için bu süre kabul edildi.
- **Uydurmayı nasıl önlüyorsun?** Model yalnız getirilen parçaları görüyor. Alıntı kaynakta yoksa cevap yeniden yazdırılıyor, yine yoksa "Bu bilgi dokümanda yok." deniyor. Hataları tamamen bitirmiyor; doğru alıntıyı yanlış yorumlayabiliyor.
- **Neden bu embedding ve arama yöntemi?** Seçenekleri aynı soru setiyle ölçtüm. Ölçümler: `docs/RESULTS.md` ve `eval/results/F14_sonuc.md`.
- **Puanları kim verdi?** 63 soruluk sette 8B modeli hakem oldu. Mevzuat testinde önceki koşuları yapay zekâdan yardım alarak, son koşunun 115 cevabını kendim puanladım. Son koşu için de yapay zekâ yardımıyla ön puan çıkarmıştım. Rastgele 24 soruyu ön puanları görmeden puanladım: iki puanlama büyük ölçüde uyumlu (korelasyon 0,94), benimki ortalama 5,5 puan daha yüksek. Temel yapılandırmanın 36,4'ü ön puandır; aynı puanlamayla son hâl 70,1.
- **Yapay zekâ kullandın mı?** "Evet, yazılımı geliştirirken yapay zekâ araçlarından yardım aldım." Ardından kendi yaptıklarını ve bir tasarım kararının gerekçesini kendi cümlelerinle anlat.
- **BİLGE nedir?** TÜBİTAK BİLGEM'in Türkçe odaklı, 9 milyar parametreli açık Base modeli. Topluluğun hazırladığı resmî olmayan bir sürümünü kullandım; bu, TÜBİTAK onayı anlamına gelmez.

## Prova kontrol listesi

- [ ] 1–9. adımlar hatasız, süreler yukarıdakine yakın
- [ ] `[n]` numarası sağdaki paneli açıyor, PDF doğru sayfada
- [ ] Durdur, Yeniden üret ve Kopyala çalışıyor
- [ ] Yükleme, Excel cevabı ve analiz raporu sorunsuz
- [ ] BİLGE'ye geçiş ve 8B'ye dönüş denendi
- [ ] Ollama kapalıyken Türkçe uyarı çıkıyor
- [ ] Hazır cevapları kendi cümlelerinle söyleyebiliyorsun
