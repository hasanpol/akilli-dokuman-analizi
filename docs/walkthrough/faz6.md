# Faz 6 · Sohbet deneyimi

Faz 6, backend’in sohbet API’sini kullanıcının görebildiği akışa bağlar. `/chat/:id` adresi sohbet ayrıntısını ister ve kaydedilmiş mesajları gösterir. Yeni sohbet adresinde composer ilk soruyla birlikte sohbet kaydı oluşturur.

## Mesaj görünümü

`MessageView` kullanıcı ve asistan balonlarını ayırır. Asistan cevabı `react-markdown` ve `remark-gfm` ile başlık, liste, kod ve tablo biçimlerine çevrilir. HTML içeriği atlanır. Cevaptaki `[1]` gibi atıflar kaynak metnini tooltip olarak gösterir ve PDF’in `#page=N` adresini yeni sekmede açar.

## Akış

`useChatStream` `sendMessage` fonksiyonunu çağırır. `status`, `meta`, `token`, `done` ve `error` olayları geldikçe geçici asistan mesajı güncellenir. `AbortController` Durdur düğmesine bağlıdır. Akış tamamlanınca sohbet ve sidebar sorguları yeniden okunur.

`useChatScroll` kullanıcı aşağıdaysa yeni token geldikçe son satıra gider. Kullanıcı yukarı çıktıysa otomatik hareket durur ve “En sona git” düğmesi görünür. Programatik kaydırma, topbar’ın kullanıcı kaydırması sanılmaması için ortak yardımcıyı kullanır.

## Composer

Composer Enter ile gönderir, Shift+Enter yeni satır açar. PDF dosyaları düğme veya sürükle-bırak ile yükleme kuyruğuna gönderilir. Kapsam kutucukları sohbetin `scope` alanını PATCH eder. Yeni sohbet ekranında seçim Zustand taslağında tutulur. Model ve sıcaklık da gönderim gövdesine eklenir.

## Durumlar ve parçalar

Boş sohbet, backend bağlantı hatası, modelin kapalı veya yükleniyor olması, eksik model, “dokümanda yok”, durdurulmuş cevap ve hata cevapları açıklayıcı metinlerle gösterilir. `SourcesPanel` arama metnini, dosya/sayfa bilgisini, skoru ve alıntıyı açılır panelde gösterir.

## Doğrulama

`scripts/check.ps1` sekiz kontrolle yeşil kaldı. 236 Python testi ve 18 Vitest testi geçti. Geçici `ADA_DATA_DIR` ile gerçek backend ve Chromium testinde yeni sohbet POST 201, mesaj SSE POST 200 ve cevap metni arayüzde görüldü. Test sürecinde gerçek `data/` klasörüne yazılmadı.
