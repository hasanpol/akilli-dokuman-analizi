# Faz 17: Karadelik teması

Bu fazda uygulamanın ne yaptığı değişmedi, yalnız görünüşü değişti: arka plan, logo, simge ve renkler.

## 1. Renkler nerede duruyor?

Ana renkler `frontend/src/styles/tokens.css` dosyasında birer **değişkendir**:

```css
--brand-700: #8f4512;  /* düğmelerin bakır rengi */
--ink: #fbf5ef;        /* yazı rengi */
```

Başka dosyalar `var(--brand-700)` yazarak bu rengi kullanır. Değişkeni değiştirince onu kullanan her yer değişir. Yarı saydam renkler ise `rgba(143, 69, 18, 0.42)` biçimindedir: ilk üç sayı kırmızı, yeşil ve mavi miktarı, sonuncusu opaklıktır (0 görünmez, 1 tam dolu). Bunlar `glass.css` ve `global.css` içindedir.

## 2. Arka plan üç kattır

1. **Fotoğraf:** `karadelik.webp`, 2944×1752 piksel. Ekrandan büyük olduğu için bulanıklık olmadan net görünür. Önce 4 px, sonra 1,5 px bulanıktı; yüksek çözünürlüklü fotoğraf gelince kaldırıldı (K-55).
2. **Örtü:** fotoğrafın üstünde yarı saydam koyu bir geçiş. Solda 0,62, sağda 0,78. Sağ taraf daha koyu, çünkü karadeliğin beyaz halkası orada ve üstündeki yazının okunması gerekiyor.
3. **Işımalar:** köşelerde çok hafif bakır ışıklar (`body::after`).

## 3. Logo nasıl saydam oldu?

Gönderilen logonun arkası koyu kahverengiydi. Olduğu gibi konsaydı ekranda bir dikdörtgen görünürdü. Her pikselin zeminden ne kadar parlak olduğu hesaplandı ve bu değer opaklık yapıldı: zemin görünmez, parlak çizgiler dolu, camın içi yarı saydam oldu.

## 4. Neden hâlâ biraz yeşil var?

Yeşil nokta "model hazır", yeşil çerçeve "ölçüm geçti" demektir. Bunlar süs değil bilgidir; bakır olsalardı düğmelerle karışırlardı. Üniversitenin amblemi de kendi renginde kaldı.

## 5. Kontrast nedir?

Yazı ile arkasındaki rengin parlaklık oranıdır. Erişilebilirlik kuralı küçük yazıda en az 4,5:1 ister. Sayfaların ekran görüntüsünde her yazının arkasındaki gerçek pikseller ölçüldü.
