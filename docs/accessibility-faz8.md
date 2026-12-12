# Faz 8 erişilebilirlik denetimi

12 Aralık 2026. Geçici veri kopyası, headless Chrome, üç ana rota. Satıcı kodu değiştirilmedi.

| Kontrol | Sonuç / kanıt |
|---|---|
| Türkçe belge dili | `index.html`: `lang="tr"` |
| İkon düğmeler ve form adları | Chrome DOM taraması: üç rotada adsız görünür düğme 0, adsız erişilebilir alan 0. `aria-hidden` satıcı girdileri hariç. |
| Ana içeriğe geçiş | Yeni atlama bağlantısı odağı `main-content` üzerine taşıdı. |
| Görünür klavye odağı | CSS `:focus-visible`: 3 px başarı rengi, 3 px uzaklık. Gerçek klavye turu ayrıca gerekli. |
| Akan cevap bildirimi | Geçici asistan mesajında `aria-live="polite"`, `aria-atomic="false"`; hata `role="alert"`. |
| Azaltılmış hareket | Chrome reduce emülasyonunda topbar 0,00001 sn; uygulama genelinde animasyon/geçiş kısaltılır. |
| WebGL yedeği | WebGL kapalı, bağlam 0; üç rota başlıkları ve formlar açıldı. |
| Yatay taşma | 1440 px üç rotada belge genişliği ekranı aşmadı. |
| Temel renk kontrastı | ink/base 16,32:1; muted/base 10,77:1; ink/brand-700 6,41:1. Hesap sRGB bağıl parlaklığıyla yapıldı. |
| Tablo ve ilerleme | Deney tablosu başlığı ve sütun kapsamı; dosya ilerleme çubukları dosya adıyla etiketli. |

Kullanıcı elle doğrulamalı: bütün menü/iletişim kutularında Tab/Shift+Tab/Escape ve odak dönüşü; ekran okuyucuda canlı cevap deneyimi; fotoğraf üzerindeki yarı saydam camın bütün durumlarında AA kontrastı; yüzde 200 yakınlaştırma ve mobil dokunma. Temel renk çiftleri ölçümü, bütün cam piksellerinde AA doğrulandığı anlamına gelmez. Bu nedenle tam erişilebilirlik kabulü henüz kapanmış değildir.

**Karar (PLAN K-26):** Elle tur F9.5 demo provasına taşındı. Provada işaretlenecek liste:

- [ ] Topbar, sidebar, menüler ve iletişim kutularında Tab / Shift+Tab / Escape; kapanınca odak açan düğmeye döner
- [ ] Ekran okuyucu (Windows Ayarlar → Erişilebilirlik → Ekran Okuyucusu, Ctrl+Win+Enter): akan cevap okunuyor, hata bildiriliyor
- [ ] Arka plan fotoğrafı üstünde camın bütün durumlarında (normal, üzerine gelme, odak, devre dışı) metin okunaklı
- [ ] Tarayıcı %200 yakınlaştırmada yatay kaydırma yok, işlevler kullanılabilir
- [ ] Mobil genişlik (390 px) ve dokunma: çekmece açılıp kapanıyor
- [ ] PLAN §6.3 T1–T8 ve §6.4 S1–S8 tek tek denendi
