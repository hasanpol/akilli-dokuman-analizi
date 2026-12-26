# Faz 18 sonucu: ÇÜ mevzuat testinin son koşusu (25 Aralık 2026)

Koşu `mevzuat_f18` (sürüm `0a6f5a1`): 116 senaryo, 128 mesaj, 53 belge, yalnız Ministral 8B, uygulamanın kendi `ChatService`'i ve varsayılan ayarları. Hata yok, 29,8 dakika. Karşılaştırılan koşu 17 Aralık'taki `mevzuat_f14b` ([F14_sonuc.md](F14_sonuc.md)).

## Yazarın puanları (27 Aralık, ana sonuç)

16 ve 17 Aralık koşuları yapay zekâdan yardım alınarak puanlandı. Son koşunun 115 cevabını Hasan puanladı: ortalama **71,1**; 55 Başarılı, 51 Kısmen, 9 Başarısız. Saklı 33 soru 68,8, geliştirme soruları 72,0. Gruplar: P 73,2, Ö 71,6, R 66,8, MT 60,5, A 69,4. Teslim tablosundaki puan ve sonuç sütunları bu puanlardır.

| | 24 soru | Kalan 91 soru |
|---|---|---|
| Ön puan / yazarın puanı | 74,3 / 79,8 | 68,9 / 68,8 |
| Ortalama mutlak fark (en büyük) | 8,3 (18) | 2,0 (5) |
| Aynı sınıf | 16/24 | 91/91 |

24 soru, ön puanlar görülmeden puanlandı. 91 soruda iki puan neredeyse aynı olduğu için bu bölüm bağımsız uyum kanıtı sayılmaz.

Aşağıdaki bölümler, son koşuya yapay zekâ yardımıyla verilen **ön puanları** kullanır: 16 ve 17 Aralık koşuları yalnız öyle puanlandı, karşılaştırma aynı puanlamayla yapılmalı.

## Sonuç (ön puanlar)

| | Başlangıç (16 Aralık) | 17 Aralık | **25 Aralık** |
|---|---|---|---|
| **Toplam, 115 soru** | 36,4 | 70,6 | **70,1** |
| Saklı 33 soru | 34,8 | 69,1 | 69,0 |
| Geliştirme, 82 soru | 37,0 | 71,2 | 70,5 |
| Başarılı (≥ 80) / Kısmen / Başarısız (< 40) | 13 / 43 / 59 | 51 / 55 / 9 | **49 / 57 / 9** |
| Kaynak numarası taşıyan cevap | 0/128 | 123/128 | 123/128 |
| Cevabın tamamı, ortanca (en uzun) | 6,4 sn (94,6) | 12,9 sn (24,8) | 12,6 sn (27,6) |

| Grup | Soru | 17 Aralık | 25 Aralık |
|---|---|---|---|
| Personel (P) | 33 | 71,8 | 71,3 |
| Öğrenci (Ö) | 58 | 71,0 | 71,1 |
| İleri (R) | 10 | 68,7 | 64,5 |
| Çok turlu (MT) | 4 | 58,0 | 58,5 |
| Kandırmaca (A) | 10 | 70,7 | 70,1 |

## Ne değişti?

116 senaryonun 102'sinde cevap birebir aynı, 14'ünde farklı. Puanı değişenler:

| Soru | 17 Aralık | 25 Aralık | Neden |
|---|---|---|---|
| MT02 | 62 | 72 | Yüksek puanın tek başına yetmediğini artık söylüyor |
| Ö40 | 75 | 78 | Taban puan şartı eklendi, AKTS şartı düştü |
| P24 | 62 | 60 | Savunma verilmezse ceza verilemeyeceğini söylüyor |
| P31 | 72 | 68 | Son onayı Rektörlük yerine ARGES'e veriyor |
| A10 | 88 | 82 | Mevcut metne göre cevap verdiğini açık söylemiyor |
| MT01 | 60 | 52 | Merkezi puan yoluna yanlış puan formülü uyguluyor |
| P16 | 82 | 72 | Kurul onayı ve görevleri aksatmama şartı yok |
| R05 | 72 | 60 | Diğer şartlarda eski yönetmeliğin sürdüğünü söylüyor |
| R04 | 60 | 45 | Not hesabı yanlış |
| R06 | 85 | 70 | Bölüm ve birim kurulu kararı düştü |

P26, Ö41, Ö48 ve MT04'ün cevabı değişti, puanı değişmedi. Arada arama, istem ve model ayarı değiştirilmedi. En olası neden, belgelerin artık GPU'da gömülmesi (K-48): alt sıradaki parçaların yeri değişince modelin önüne farklı metin geliyor. Bu neden ayrıca sınanmadı.

## Kalan hatalar

| Neden | Soru | Kayıp puan |
|---|---|---|
| Yanlış bilgi | 25 | 1306 |
| Doğru ama zorunlu bilgi eksik | 31 | 1027 |
| Beklenen davranış yok | 5 | 220 |
| Başka konunun hükmü | 2 | 150 |
| Eksik bilgiyi sormadan kesin konuşma | 3 | 145 |

- **Yaklaşık beş cevaptan biri yanlış bilgi içeriyor.** Kullanıcı "Dayanak"taki alıntıyı okumalı.
- Başarısız 9 soru: P05 (8), P20, Ö04, Ö55, R10 (15), P01 (25), P08, Ö43, A07 (35).
- Gereken metnin tamamının modele verildiği 72 soruda da ortalama 74,3. Kaybın çoğu arama değil, 8B'nin metni yanlış yorumlaması.
- "Yok" denen beş soruda (P34, R08, R09, A04, A09) bilgi gerçekten belgede yok.

## Puanların kontrolü

Rastgele seçilen 24 soruyu Hasan, mevcut puanları görmeden ayrıca puanladı. Kontrol dosyasında bu puanlar yazmıyordu.

| | Mevcut puan | Kontrol puanı |
|---|---|---|
| Ortalama, 24 soru | 74,3 | 79,8 |
| Başarılı / Kısmen / Başarısız | 10 / 13 / 1 | 16 / 7 / 1 |

- Korelasyon (Pearson) **0,94**. Fark 24 sorunun 18'inde en çok 10, 23'ünde en çok 15 puan; en büyüğü 18 (Ö45).
- Kontrol puanı ortalama **5,5 puan daha yüksek** (%95 güven aralığı 2,3–8,4). 19 soruda daha yüksek, 2'sinde aynı, 3'ünde daha düşük.
- Sınıf 16/24 soruda aynı (Cohen κ 0,41). Değişen 8 sorunun 6'sında iki puan 80 sınırının iki yanında.
- Sıralama tutarlı, mevcut puanlama biraz daha katı. Bu kontrolden sonra ön puanlar (70,1) değiştirilmedi.
- Kontrolü yapan projenin sahibidir. "Referans doğru mu?" sütununu doldurmadı; bu iş ayrı yapıldı (aşağıda).

### 24 sorunun referansları

Aynı 24 sorunun referans cevabı, yapay zekâdan yardım alınarak kaynak belgelerin metniyle yeniden karşılaştırıldı: **23'ü doğru, 1'i kısmen hatalı.**

- **Ö17 (yatay geçiş):** referans, ortalamayla geçişte hep eşdeğer program şartı arandığını söylüyordu. Bu şart yalnız kurumlar arası geçişte var (Md. 9/1); üniversite içinde merkezi puan için bir alt sınır aranıyor (Md. 8/5). Kurumlar arasında 70 ortalama yerine taban puanı sağlamanın yettiği de eksikti (Md. 9/2).
- Referans, referans dosyasında ve teslim tablosunda düzeltildi (25 Aralık). Puan (65) değiştirilmedi; ne olursa olsun 70,1'lik ortalama en çok 0,6 puan oynar.
- Bu karşılaştırma kullanıcı onayı yerine geçmez. Ayrıntı: `kontrol_referans_24_f18.xlsx` (git dışı).

### Kalan 74 referans

Kullanıcı onayı olmayan öbür 74 referans da aynı yolla karşılaştırıldı: **73'ü doğru, 1'inde eksik vardı.** Böylece puanlanan 115 referansın hepsi ya kullanıcı onayından (21) ya da bu karşılaştırmadan (94) geçti.

- **Ö23 (yatay geçişle gelenin muafiyeti):** referans "kural olarak en az CC" diyordu, istisnayı yazmıyordu. Not ortalamasıyla geçişte ve ortalaması 2,00 veya üzeri olan merkezi puanla geçişte CC aranmaz (Md. 7/2). Referans dosyasına ve teslim tablosuna eklendi. Puan (52) değişmedi: gerekçesi başka eksiklerdi (10 iş günü, transkript, ders içerikleri).
- Doğru sayılan 8 referansta (Ö26, Ö35, Ö44, Ö47, R03, R07, A01, MT01) sonucu değiştirmeyen küçük bir ayrıntı eksik; not edildi, metin değiştirilmedi.
- Ayrıntı: `kontrol_referans_74_f18.xlsx` (git dışı).

## Okurken dikkat

- Proje dışından bir değerlendirici yok; ana sonucu projenin yazarı puanladı.
- Ön puanlama kör değildi. Cevabı değişmeyen 102 soruda 17 Aralık puanı korundu; bu cevaplar yeniden okundu ve gerekçeleri yazıldı. Değişen 14 cevap eski cevap ve puan görülerek puanlandı.
- 17 Aralık'ta "yanlış bilgi" 21 soruydu. Artışın biri (P24) kısmen etiket farkı: eski cevapta da benzer hata vardı, "eksik" sayılmıştı.
- Saklı 33 soru 17 Aralık'ta bir kez puanlandığı için artık hiç görülmemiş sayılmaz; o tarihten sonra onlara göre değişiklik yapılmadı.
- Referans cevapların 94'ünü kullanıcı kendisi kontrol etmedi; bunlar yapay zekâdan yardım alınarak kaynak metinle karşılaştırıldı (yukarıda). P29'un referansı kesinleşmedi; cevabı tabloda var, puanı yok.
