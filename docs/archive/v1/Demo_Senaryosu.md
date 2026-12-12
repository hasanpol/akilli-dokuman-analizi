# Demo senaryosu (5 dakika)

Sunumun iskeleti. Her adımda **ne yapacağın** ve **ne söyleyeceğin** yazıyor. Süreler yaklaşık.

## Hazırlık (sunumdan önce, 2 dakika)
- Ollama açık (saat yanında lama simgesi).
- Uygulamayı bir kez açıp kapat (ilk açılış modeli belleğe yükler, demoda bekletmez).
- Kenar menüsü **Kütüphane**'yi boşalt (🗑) ki yükleme canlı gösterilsin. Ya da zaman kısaysa dokümanları yüklü bırak ve 2. adımı anlatarak geç.
- Masaüstünde `deneme.pdf` ve `isg_kanunu_6331.pdf` hazır olsun (ikisi de `Veri` klasöründe).
- `Veri\deneyler.csv` Excel'de, `Notlar\Faz5_Raporu_2026-12-02.docx` Word'de arkada açık olsun.

## 1. Açılış (0:00–0:30)
**Yap:** Masaüstündeki "Akıllı Doküman Analizi" simgesine çift tıkla.
**Söyle:** "Sistem tamamen bu bilgisayarda çalışıyor; internet ya da ücretli bir servis yok. Dil modeli Mistral'ın Ministral 3B modeli, Ollama ile yerelde çalışıyor."

## 2. İki PDF yükleme (0:30–1:15)
**Yap:** Mesaj kutusundaki **+** ile `deneme.pdf` ve `isg_kanunu_6331.pdf`'i birlikte seç, gönder. İlerleme çubuğunu göster. Kenar menüsünde iki dokümanın "x sayfa · y parça" bilgisini göster (4 sayfa · 18 parça, 28 sayfa · 168 parça).
**Söyle:** "PDF sayfa sayfa okunuyor, 500 karakterlik parçalara bölünüyor, her parça embedding modeliyle vektöre çevrilip Chroma veritabanına kaydediliyor. Kütüphane kalıcı; uygulamayı kapatıp açınca yeniden işlemiyor."

## 3. Basit soru (1:15–2:00)
**Yap:** "Embedding nedir?" diye sor. Cevabın altındaki kaynağı (deneme.pdf – s. …) ve **Kullanılan parçalar** kutusunu aç.
**Söyle:** "Soru da vektöre çevriliyor, en yakın 4 parça bulunuyor ve modele sadece bu parçalar veriliyor. Cevabın hangi sayfadan geldiği her zaman görünüyor, yani cevap kontrol edilebilir."

İkinci doküman için (zaman varsa): "İşveren risk değerlendirmesi yapmak zorunda mı?" → cevap kısa ("Evet, zorundadır."), kaynak isg_kanunu_6331.pdf – s. 3, 8, 20. Kaynak sayfayı **PDF Metni** sekmesinde açıp maddeyi göstermek etkili olur.

Provada (11 Aralık, iki kez, boş kütüphaneyle) süreler: iki PDF'in yüklenmesi 4–9 sn, ilk soru 2–11 sn (ilk soruda model belleğe yüklenir), sonraki sorular 1–2 sn. İki provada cevaplar birebir aynı çıktı.

## 4. Devam sorusu (2:00–2:45)
**Yap:** Hemen ardından "Bunun RAG'deki görevi ne?" diye sor.
**Söyle:** "'Bunun' kelimesi tek başına anlamsız. Sistem bağlantı kelimesini görünce önceki soruyla birleştirip arıyor, modele de son 3 soru-cevabı veriyor. Modelle soruyu yeniden yazdırmayı da denedim ama 3B model 10 sorunun 3'ünde uydurdu, bu yüzden basit birleştirmeyi seçtim."

## 5. Dokümanda olmayan soru (2:45–3:15)
**Yap:** "Türkiye'nin başkenti neresi?" diye sor.
**Söyle:** "Model bunu bilir ama dokümanda olmadığı için 'Bu bilgi dokümanda yok.' diyor. Sistemin amacı dokümana sadık kalmak, uydurmamak."

## 6. İçini gösterme (3:15–3:45)
**Yap:** **Arama Denemesi** sekmesinde "Embedding nedir?" yaz; gelen parçaları ve sıralarını göster. (İsteğe bağlı: **Parçalar** sekmesi.)
**Söyle:** "Cevabın kalitesi önce doğru parçanın bulunmasına bağlı. Bu sekme aramanın ne getirdiğini doğrudan gösteriyor."

## 7. Deney sonuçları (3:45–4:45)
**Yap:** `Veri\deneyler.csv` (ya da rapordaki tabloyu) göster.
**Söyle (sayılar):**
- 63 soruluk test setinde doğru parça ilk 4 içinde gelme oranı (Recall@4) **0,95**.
- Parça boyutu 300, 500, 800, 1000 denendi; en iyisi **500/50**.
- İstem (talimat) değişikliğiyle 3B modelin doğruluğu **%67 → %80**; 8B **%85** ama ~5 kat yavaş. Hız için varsayılan 3B.
- 18 soruluk ilk karşılaştırma: 3B %81 / 0,67 sn, 8B %94 / 4,1 sn.

## 8. Kapanış (4:45–5:00)
**Söyle:** "Hata durumları da ele alındı: Ollama kapalıysa, model eksikse, PDF şifreli/bozuk/taranmışsa uygulama çökmeden Türkçe mesaj veriyor; 112 sayfalık PDF 20 saniyede işleniyor. Sınırlar: taranmış PDF için OCR yok, tablolar parçalanırken bölünebiliyor, test setini tek kişi puanladı."

## Soru gelirse hazır cevaplar
- **Neden yerel model?** Gizlilik (doküman dışarı çıkmıyor), ücretsiz, internetsiz.
- **Neden 3B?** 6 GB ekran kartına sığıyor, cevap ~0,5 sn; 8B sığmadığı için ~5 kat yavaş.
- **Halüsinasyonu nasıl önlüyorsun?** Sistem talimatı + sadece getirilen parçalar + "dokümanda yok" kuralı; 6/6 "yok" sorusunda doğru davrandı.
