# Faz 8: Kaliteyi ölçmek

Bu fazın amacı yeni bir ekran eklemek değil, mevcut uygulamanın hata ve yük altında nasıl davrandığını kanıtlamaktır. Tamamlanma durumu `ILERLEME.md`, ölçüm sonuçları `RESULTS.md` içinde tutulur. Açık kalite kapısı varsa faz etiketi atılmaz.

## Kapsam ve hata testleri

Python kapsam aracı, test sırasında hangi satırların ve karar dallarının çalıştığını sayar. `app/rag` ve `app/services` için dal dahil toplam %97 ölçüldü; her modül en az %93. Ham çıktı `eval/results/f8-coverage.json` dosyasındadır. Bu oran cevapların doğru olduğunu söylemez; cevap kalitesi ayrıca gerçek modellerle ölçülür.

Frontend testleri Enter ile gönderme, Shift+Enter ile satır açma, boş soruyu engelleme, çift gönderimi engelleme ve Durdur davranışını sınar. `useChatStream.test.tsx`, gelen hata mesajını ve sorgu önbelleğinin yenilenmesini kontrol eder.

Hata tatbikatında gerçek veri kullanmak yerine geçici SQLite ve kontrollü model hataları kullanılır. Model yoksa soru saklanır; sağlayıcı birkaç token sonra çökerse yarım cevap hata durumuyla saklanır. Backend'e hiç erişilemiyorsa composer metni temizlemez. Böylece kullanıcı sorusunu yeniden yazmak zorunda kalmaz.

## Daha küçük ilk yükleme

`AppShell.tsx` sayfaları `lazy` ile yükler. Kullanıcı Dokümanlar ekranındayken sohbetin Markdown kodunu indirmek zorunda kalmaz. `Suspense` kod gelene kadar Türkçe yükleniyor mesajı gösterir.

`frontend/scripts/check-budget.mjs`, build çıktısını okur. İlk açılışın statik JS bağımlılıklarını, bütün JS dosyalarını ve en büyük görseli ölçer. Sınırlar sırasıyla 300.000 bayt gzip, 400.000 bayt gzip ve 250.000 bayttır. Bir sınır aşılırsa build başarısız olur. Bu, sonraki değişikliklerde fark edilmeden büyümeyi önler; gerçek cihazdaki akıcılık ayrıca ölçülmelidir.

## Erişilebilirlik

Ana içeriğe geç bağlantısı klavyeyle uzun yan menüyü atlamayı sağlar. Akan asistan cevabı `aria-live="polite"` ile ekran okuyucuya bildirilir. İlerleme çubukları dosya adını taşır. Hareket azaltma tercihinde geçişler kısaltılır. Denetimin kanıtları ve elle yapılması gerekenler `accessibility-faz8.md` dosyasındadır.

## Regresyonu okumak

Arama ölçümü, doğru kanıtın ilk sonuçlarda gelip gelmediğini sayar. Üretim ölçümü aynı 63 soruyu üç modelle sorar. `eval/runners` gerçek uygulama servislerini geçici kütüphanede kullanır. Eski sonuçlar yeni koşunun sonucu gibi sunulmaz. Başarısız bir kalite kapısı, modelin ya da aramanın sessizce değiştirilmesi için gerekçe değildir; önce farkın nedeni bulunmalı ve yeniden ölçülmelidir.

## Bir ders: sayı düştü ama kod suçsuzdu

F8'de Recall@1 0,72'den 0,70'e düştü; 57 sorudan yalnız biri bir sıra aşağı kaydı. İlk akla gelen "kodda bir şey bozuldu" olur. Kontrol sırası şöyle oldu:

1. **Kod değişti mi?** `git diff` ile dense arama yolu karşılaştırıldı: davranış değişikliği yok. Parça sayısı (186) ve `index_version` da aynı.
2. **Ortam değişti mi?** Ollama'nın kayıt dosyaları okundu: Ollama sabah 07:18'de kendiliğinden 0.40.21'den 0.40.22'ye güncellenmiş. F2 ölçümü bundan önce, F8 ölçümü sonra.
3. **Adil karşılaştırma:** Eski v1 kodu (`Kod/olcum.py`) bugünkü Ollama ile, diske yazmadan çalıştırıldı. v1 de 0,70 verdi ve 57 sorunun hepsinde v2 ile aynı sıralamayı üretti.

Sonuç: v2, v1'in gerisinde değil. Değişen, embedding'i hesaplayan programın sürümüydü. Bu yüzden kalite kapısı "aynı ortamda v1 ile karşılaştır" diye netleştirildi (PLAN K-24). Jüri "neden 0,72 değil?" diye sorarsa cevap budur. Ayrıntı: `eval/results/f8_v1_ayni_ortam.md`.
