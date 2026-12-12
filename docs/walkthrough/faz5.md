# Faz 5 · Tarayıcıdaki uygulama kabuğu

Akıllı Doküman Analizi açıldığında sol panelde sohbetler, belgeler ve model durumu görünür. Ortadaki üç sayfa şimdilik kendi başlığını gösterir. Bir sohbeti seçmek adresi değiştirir. Mesajları göstermek ve soru yazmak Faz 6 kapsamındadır.

## İki süreci çalıştırmak

Proje kökünde iki PowerShell penceresi kullan. Birincisinde `scripts\dev-backend.ps1`, ikincisinde `scripts\dev-frontend.ps1` çalıştır. Tarayıcıda `http://localhost:5173` adresini aç. Her pencere kendi sunucusunu Ctrl+C ile kapatır. Yeni bir proje kopyasında önce `frontend` içinde `npm ci` ile kilit dosyasındaki paketleri kur. Kurulum sonrasında font, kampüs fotoğrafı, logo ve cam kodu bilgisayardan yüklenir.

Tarayıcı `/api/conversations` ister. Vite bu isteği 8000 portundaki FastAPI'ye iletir. Böylece iki sunucu ayrı çalışırken tarayıcı tek adres kullanır. `scripts/check.ps1` hem Python hem arayüz kontrollerini çalıştırır.

## Bir sohbet satırı nereden geliyor?

1. `main.tsx` React'i sayfaya bağlar. `app/App.tsx` adrese göre Sohbet, Dokümanlar veya Laboratuvar kabuğunu açar. Örneğin `/chat/abc` adresindeki `abc` sohbet kimliğidir.
2. `components/layout/sidebarData.ts` listeleri TanStack Query ile ister. Bu araç, aynı listeyi kullanan topbar ve sidebar arasında sonucu paylaşır. Kalıcı sohbet kaydı backend'in SQLite veritabanındadır.
3. `features/conversations/group.ts` sunucunun UTC tarihini yerel takvime çevirir. Gece yarısının iki tarafında birkaç dakika arayla açılan iki sohbet Bugün ve Dün gruplarına düşebilir.
4. `ConversationList.tsx` satırları çizer. Yeniden adlandırmada yeni başlık PATCH ile sunucuya gider. Sunucu kabul edince liste yeniden okunur. Silme işleminde önce onay istenir.
5. Kütüphanedeki kutucuğu işaretlemek açık sohbetin kapsamını günceller. Yeni sohbet ekranında seçim taslakta tutulur ve oluşturma isteğiyle birlikte gönderilir. PDF eklenince sunucu bir iş kimliği döndürür. Panel iş listesinden ilerlemeyi, tamamlandığında belge listesinden sayfa ve parça sayısını alır.

## Görünüm ve kullanıcı tercihleri

`styles/tokens.css` yeşil tonlarını, boşlukları, köşeleri ve süreleri tanımlar. Bir rengi buradan değiştirmek onu kullanan yüzeyleri birlikte günceller. `components/ui/` cam parçalara Türkçe etiketleri ve marka rengini verir. Satıcı dosyaları `components/liquid-glass/` içindedir. Sürüm ve lisans aynı klasörde saklanır. `/dev/glass` geliştirme vitriniyle yerel fontu, renkleri ve sıcaklık kontrolünü görebilirsin.

Sohbet ve belge satırları düz HTML ve CSS kullanır. Panel ve topbar cam çizim motorunu paylaşır. Sıcaklık kontrolü ayrı bir çizici kullanır. Her belgeye ayrı bir cam kutucuk koymak GPU kaynaklarını gereksiz yere artırır.

Ctrl+B masaüstünde geniş panel ile dar ray arasında geçiş yapar. `app/preferences.ts` bu tercihi, varsayılan modeli ve sıcaklığı Zustand üzerinden tarayıcıda saklar. Mobilde menü açıldığında tarayıcının modal diyaloğu klavye odağını çekmece içinde tutar.

## Topbar neden kayboluyor?

`hooks/useScrollDirection.ts` etkin sayfanın kaydırma alanını izler. Aşağı hareket toplamda 24 pikseli aşınca topbar gizlenir. Yukarı 4 piksel hareket onu geri getirir. Sayfanın ilk 8 pikselinde görünür kalır. Topbar sayfanın üzerinde durduğu için bu hareket yazıyı kaydırmaz. Hareket azaltma tercihi açıksa geçiş anlıktır.

Gelecekte yanıt akarken sayfayı alta almak için `scrollToEnd` kullanılır. Bu fonksiyon kaydırmayı başlatmadan önce hook'a hareketin uygulamadan geldiğini bildirir.

## API tipleri ve akış

Backend çalışırken `frontend` içinde `npm run gen:api` komutu OpenAPI şemasını okuyup `src/types/api.gen.ts` dosyasını üretir. Örneğin belge sayfa sayısı için arayüzün kullandığı alan `page_count` olur. Şema değişirse bu komut tekrar çalıştırılır.

`lib/api.ts` normal istekleri ve Türkçe hata yanıtlarını okur. `lib/sse.ts` bir soru gönderirken POST isteğinin cevabını küçük parçalar hâlinde alır. Bir paketin ortasında Türkçe harf, satır veya JSON kesilebilir. Okuyucu gelen baytları çözer, satırları biriktirir ve boş satıra ulaştığında olayı teslim eder. `token` bir metin parçası, `done` cevabın tamamlandığı bilgisidir. `error` sunucunun açıklamasını taşır. Çağıran kod `AbortController.abort()` ile isteği durdurabilir. Faz 6 mesaj ekranı bu istemciyi kullanacak.

## Kontrolü tekrarlamak

Kabul kanıtları ve kullanıcı elle doğrulamalı maddeler [İLERLEME günlüğünde](../ILERLEME.md). Veri değiştiren denemelerde backend'i başlatmadan önce `ADA_DATA_DIR` için geçici bir klasör seç. Böylece sohbet oluşturma, kapsam değiştirme ve silme denemeleri kendi kütüphanenden ayrı çalışır.
