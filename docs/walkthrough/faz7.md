# Faz 7: Dokümanlar ve Laboratuvar

Bu faz, hazır backend'in belge ve arama işlevlerini React arayüzüne bağlar. Python kodu ve arama algoritmaları değişmedi.

## Doküman yüklemek

`frontend/src/features/documents/DocumentsPage.tsx`, dosyaları `FormData` içine koyup `/api/documents` adresine gönderir. Sunucu hemen bir iş başlatır; PDF'nin işlenmesi arka planda devam eder. Sayfa `/api/jobs` listesini saniyede bir okuyarak her dosyanın ilerlemesini ve Türkçe mesajını gösterir. İş bittiğinde belge listesi yenilenir.

Başarısız dosya bellekte duruyorsa tekrar gönderilebilir. Sayfa yenilendiğinde tarayıcı dosya seçimini korumadığı için kullanıcı dosyayı yeniden seçer. Sil düğmesi önce onay penceresini açar; onaydan sonra DELETE isteği gönderilir ve listeler yenilenir.

## Belgenin içine bakmak

`DocumentDetail.tsx` üç görünüm sunar. Önizleme, PDF'yi tarayıcının kendi görüntüleyicisinde açar. Adresteki `page` değeri PDF bağlantısının `#page=N` parçasına dönüşür. Örneğin `?page=5` beşinci sayfayı hedefler.

Metin sekmesi sayfalardaki yazıyı, Parçalar sekmesi aramada kullanılan küçük metin bloklarını gösterir. İlgili veri ancak sekme açılınca istenir. Arama kutusu listeyi süzer; `Highlight` eşleşmeleri işaretler. Belgedeki HTML metin olarak gösterilir, çalıştırılmaz. Parçanın yanındaki Sayfayı aç düğmesi PDF önizlemesine döner.

## Laboratuvarda aramayı incelemek

`LabPage.tsx`, sorgu, model, belge kapsamı ve sonuç sayılarını `/api/search` adresine yollar. Sunucudan gelen dense, BM25 ve birleşik sonuçları kendi sıraları, skorları ve süreleriyle gösterir. Böylece bir parçanın neden öne çıktığı incelenebilir. Modele gönderilecek kaynaklar ve istem de açılabilir; bu ekran cevap üretmek için kullanılmaz.

`eval/results/experiments.csv`, derleme sırasında yerel dosyadan alınır. `csv.ts`, noktalı virgülle ayrılmış alanları ve tırnak içindeki ayraçları okuyup tabloya dönüştürür. Üretimde güncel deneyleri göstermek için CSV değiştikten sonra yeniden build gerekir.

## Doğrulama ve kalan elle kabul

`scripts/check.ps1` sekiz kontrolü geçti: 236 Python ve 20 frontend testi başarılı. Yeni testler CSV ayrıştırmasını ve güvenli metin vurgusunu kontrol eder. Geçici veri kopyasıyla Chrome turunda PDF ve metin HTTP 200, 28 metin sayfası ve 27 deney satırı doğrulandı. Bozuk PDF için `PDF_UNREADABLE` görüldü.

Kullanıcı elle doğrulamalı: 112 sayfalık PDF yüklemesinin akıcılığı, atıf bağlantısının PDF görüntüleyicide doğru sayfayı açması, çoklu yükleme/tekrar/silme turu ve canlı indeksle Laboratuvar gösterimi. Büyük JavaScript paketi için Vite uyarısı devam ediyor; performans çalışmaları Faz 8 kapsamındadır.
