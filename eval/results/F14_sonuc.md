# Faz 13–14 sonucu: ÇÜ mevzuat testi ve kalite kapısı (17 Aralık 2026)

Son koşu `mevzuat_f14b`: 116 senaryo (128 mesaj), 53 belge, yalnız Ministral 8B, uygulamanın kendi `ChatService`'i ve varsayılan ayarları. Hata yok, 34 dakika.

## Sonuç

Puan 0–100 (ölçüt: `eval/README.md`). Geliştirme soruları iyileştirme sırasında okundu; **saklı sorular yalnız en sonda, bir kez** puanlandı.

| | Başlangıç (`mevzuat_temel`) | F13.6 (`mev_son`) | **Son (`mevzuat_f14b`)** |
|---|---|---|---|
| **Saklı 33 soru** | 34,8 | – | **69,1** |
| Geliştirme, 82 soru | 37,0 | 67,0 | **71,2** |
| Toplam, 115 soru | 36,4 | – | **70,6** |
| Başarılı (≥ 80) / Kısmen / Başarısız (< 40) | 13 / 43 / 59 | – | **51 / 55 / 9** |
| Belgede varken "yok" dediği için puan kaybeden soru | 36 | – | **0** (kalan 5 "yok"un hepsi doğru) |
| Kaynak numarası taşıyan cevap | 0/128 | 85/91 | **123/128** |
| Cevabın tamamı, ortanca (en uzun) | 6,4 sn (94,6) | 27,7 sn (62,6) | **12,9 sn (24,8)** |
| Cevap uzunluğu, ortanca | 15 kelime | 86 | **46** |

Başlangıçtaki kısa süre ve kısa cevaplar yanıltıcıdır: 128 mesajın 54'ü yalnız "Bu bilgi dokümanda yok." idi.

Saklı sorulardaki kazanç (+34) geliştirme sorularındakiyle (+34) aynı. Yani ayarlar yalnız bakılan sorulara uymuş değil. Saklı 33 sorunun 25'i iyileşti, 1'i aynı kaldı, 7'si geriledi (en çok A07: 70 → 35).

| Grup | Soru | Başlangıç | Son |
|---|---|---|---|
| Personel (P) | 33 | 34,8 | 71,8 |
| Öğrenci (Ö) | 58 | 34,3 | 71,0 |
| İleri (R) | 10 | 35,0 | 68,7 |
| Çok turlu (MT) | 4 | 20,0 | 58,0 |
| Kandırmaca (A) | 10 | 61,5 | 70,7 |

## Kalan hatalar

| Neden | Soru | Kayıp puan |
|---|---|---|
| Doğru ama zorunlu bir bilgi eksik | 33 | 1124 |
| Yanlış bilgi | 21 | 1123 |
| Beklenen davranış yok (ör. reddetme zayıf) | 5 | 220 |
| Başka konunun hükmü | 2 | 150 |
| Eksik bilgiyi sormadan kesin konuşma | 3 | 145 |

- 115 sorunun 72'sinde gereken metnin tamamı modelin önündeydi; ortalama orada da 74,5. **Kalan kaybın çoğu arama değil, 8B'nin metni yanlış yorumlaması.**
- "Yanlış bilgi" sayısı F13.6'daki gibi 21'de kaldı. Model artık susmuyor, ama yaklaşık beş cevaptan biri yanlış bir bilgi içeriyor. Kullanıcı "Dayanak"taki alıntıyı okumalı.
- En zayıf cevaplar: P05, P20, Ö04, Ö55, R10. P20'de kuralı ters okuyor: başvuruda ad, soyad ve imza zorunluyken "olmamalıdır" diyor; Ö04'te mazeret hakkını yanlış yorumluyor.

## Okurken dikkat

- **Puanı veren, sistemi geliştiren yapay zekâ ajanıdır**, insan değil. Saklı sorularda ilk ve son cevap kaynak numarasız ve karışık sırayla okundu; ama üslup farkı hangisinin hangisi olduğunu yer yer belli ediyordu. Hasan'ın ya da hocanın örnek bir bölümü puanlaması sonucu güçlendirir.
- Referans cevapların 94'ünü kullanıcı kontrol etmedi (F13.4).
- **P29 sonuçtan çıkarıldı.** Saklı bir soru olduğu hâlde iyileştirme sırasında yanlışlıkla çalıştırılıp okundu. Hiçbir değişiklik ona göre yapılmadı, yine de sayılmadı. Betik artık saklı soruyu denemede çalıştırmıyor.
- Dört çok turlu soru kesin bir sonuç için az.
- Son koşuda belgeler CPU'da gömülmüştü. Sonradan eklenen GPU'da yükleme (K-48) arama kapısının puanlarını değiştirmedi, ama mevzuat koşusu onunla yinelenmedi.

## Kalite kapısı (63 soruluk set, hakem 8B `h2`)

| | Önce | Son |
|---|---|---|
| Arama R@1 / R@4 / MRR | 0,70 / 0,95 / 0,818 | **0,95 / 0,98 / 0,965** |
| Devam soruları (arama) | 9/10 | **10/10** |
| 8B üretim | 98/114, "yok" 6/6 | **111/114**, "yok" 6/6, yanlış "yok" 0/57 |
| 8B, çok biçimli set | 62/62, "yok" 4/4 | 59/62, "yok" 4/4 |
| 3B üretim | 90/114, "yok" 6/6 | **101/114**, "yok" 6/6, yanlış "yok" 1/57 |
| 3B, çok biçimli set | 59/62 | 56/62, "yok" 3/4 |
| BİLGE üretim | 65/114 | 71/114, "yok" 5/6 |

**Gerileyen yer:** çok biçimli kısa dokümanlarda iki model de 3'er puan düştü. 63'lük setteki 13 ve 11 puanlık kazanca karşılık kabul edildi. Hakem 8B'nin kendisidir; puanları insan puanı değildir. Üretim kapısı, döngü durdurucu ve resmî belge uyarısından önceki kodla alındı. Bu iki ekin sonrasında mevzuat koşusunda 82 geliştirme cevabının yalnız 2'si değişti.

## Hız (`speed/f14_hiz.json`)

| Ölçüt | Faz 11 | Faz 14 |
|---|---|---|
| 8B mevzuat sorusu, tamamı | 27,7 sn (F13.6) | **12,9 sn** |
| 8B üretim | 7,8–15,9 token/sn | 33–38 token/sn |
| 3B sıcak ilk kelime / cevabın tamamı | 0,46 sn / – | 1,1 sn / 2,6 sn |
| 53 belgelik kütüphaneyi yükleme | – | 350 → **42 sn** |
| 112 sayfalık PDF | 3,9 sn | 5,9 sn (ara sürümde 23,3) |
| 10 sayfalık Word → "Hazır" | 2,3 sn | 7,9 sn |
| Açılıştan sonra ilk soru, ilk kelime | 0,69 sn (3B) | 9,4 sn (8B) |
| 112 sayfa analiz, 3B | 122 sn | 122 sn |

**Bedel:** 8B cevabı göstermeden önce alıntıyı ve değerlendirmeyi yazıyor, bu yüzden ilk kelime mevzuat sorularında ~9 saniyede geliyor. Doğruluk için kabul edildi. Hızlı cevap isteyen 3B'yi seçebilir. Küçük belgeler embedding CPU'da olduğu için birkaç saniye daha uzun sürüyor.

## Ne değişti?

8B bütünüyle GPU'da (K-44) · madde madde parçalama ve yeniden sıralamalı arama (K-45) · önce alıntı, sonra değerlendirme, sonra cevap (`rag_chat@v4`) · hesap ve alıntı denetimi, döngü durdurucu, resmî belge uyarısı (K-47) · her modele kendi ayarı (K-47) · belge yüklerken GPU'da embedding (K-48). Anlatımı: `docs/walkthrough/faz14.md`.
