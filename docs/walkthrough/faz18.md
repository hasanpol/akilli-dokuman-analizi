# Faz 18: Senaryo testinin son koşusu

Bu fazda yeni özellik yok. Danışmanın 116 sorusu uygulamanın son hâline baştan soruldu, cevaplar puanlandı ve tablo dolduruldu.

## 1. Kod neden donduruldu?

Ölçtüğün sistemle teslim ettiğin sistem aynı olmalı. Ölçümden sonra arama ya da model ayarı değişirse eldeki puan artık o sistemi anlatmaz.

## 2. Dosyalar

| Dosya | İşi |
|---|---|
| `eval/runners/senaryo.py` | Soruları uygulamaya sorar, cevapları kaydeder |
| `eval/runners/puan.py` | Puanları izler: özet çıkarır, tabloyu doldurur, kontrol dosyası üretir |
| `eval/results/F18_sonuc.md` | Sonuçların özeti |

## 3. Puanların kontrolü

`puan kontrol` komutu rastgele 24 soru seçer ve bir Excel dosyasına yazar. Verilmiş puanı **yazmaz**: görseydin farkında olmadan ona yaklaşırdın.

Sen puanladıktan sonra iki puan karşılaştırıldı:

| Ölçü | Sonuç | Ne demek? |
|---|---|---|
| Korelasyon | 0,94 | İki puanlama aynı cevapları iyi, aynı cevapları kötü buluyor (1 tam uyum) |
| Ortalama fark | 5,5 | Sen ortalama 5,5 puan daha yüksek verdin |
| Sınıf uyumu | 16/24 | "Başarılı / Kısmen / Başarısız" etiketi 16 soruda aynı |

**Sınıf uyumu neden daha düşük?** 78 ile 80 neredeyse aynı puandır, ama biri "Kısmen", öbürü "Başarılı" sayılır. Sınıfı değişen 8 sorunun 6'sında iki puan 80 sınırının iki yanında kaldı.

## 4. Jüri sorarsa

- **Sonuç neden 70,1 olarak kaldı, puanların yüksekken?** 24 soru bütün testin yaklaşık beşte biri. Puanları değiştirmek için değil, güvenilir olup olmadığını görmek için kullanıldı.
- **Kontrolün sınırı ne?** Kontrolü yapan, projenin sahibi. Dışarıdan ikinci bir değerlendirici daha güçlü olurdu.
