# Faz 9: Teslime hazırlık

Bu fazda yeni özellik yok. Amaç, uygulamayı tek tıkla açılır hâle getirmek, eski sürümü düzgünce emekliye ayırmak ve belgeleri tamamlamak.

## Tek port: FastAPI arayüzü de sunar (`backend/app/api/frontend.py`)

Geliştirirken iki sunucu çalışır: Vite (5173) arayüzü anlık yeniler, FastAPI (8000) API'yi verir. Demo bilgisayarında bu gereksiz. `npm run build` arayüzü `frontend/dist` klasörüne düz dosyalar olarak derler. FastAPI bu dosyaları kendisi gönderirse tek bir program yeter ve Node.js çalışma anında gerekmez.

`install_frontend(app, dist)` üç kural kurar:

1. `/assets/...` adresleri `StaticFiles` ile olduğu gibi gönderilir. Bu dosyaların adında içerikten üretilmiş bir özet var (`index-Dtd1mcyx.js`). İçerik değişince ad da değişir; bu yüzden tarayıcıya "bunu bir yıl önbellekte tut" (`immutable`) denebilir. `_AssetFiles` sınıfı, `StaticFiles`'ın `file_response` metodunu ezip bu başlığı ekler. Bu, kalıtımın (inheritance) küçük bir örneği: üst sınıfın işini `super()` ile yaptırıp sonucuna bir satır eklemek.
2. dist kökündeki gerçek bir dosya (ör. `/favicon.ico`) istenirse o dosya gönderilir.
3. Geri kalan her adres (`/chat/12`, `/documents`) için `index.html` gönderilir. Sayfalar arası geçişi tarayıcıdaki React Router yapar; sunucunun bildiği tek sayfa `index.html`'dir. Bu kural olmasaydı `/chat/12` adresinde F5'e basınca 404 alınırdı.

Dikkat edilen üç ayrıntı var. Birincisi, `api/` ile başlayan adresler asla `index.html`'e düşmez; yanlış bir API adresi yine Türkçe JSON hatası döndürür. İkincisi, `candidate.is_relative_to(root)` kontrolü `/../gizli.txt` gibi adreslerle dist dışına çıkılmasını engeller. Üçüncüsü, uzantılı ama olmayan bir dosya (eski bir `.js`) 404 döner. Ona `index.html` göndermek, tarayıcıda "JavaScript beklerken HTML geldi" gibi anlaşılmaz bir hataya yol açardı.

`create_app` bu fonksiyonu **en sonda** çağırır. `/{full_path:path}` rotası her adresi yakalar; kendinden önce eklenen API rotalarını gölgelemez ama sonra eklenenleri gölgeler. Testlerde bunu bizzat gördük: bir test, uygulama kurulduktan sonra rota ekliyordu ve gerçek `frontend/dist` varken o rota çalışmadı. Çözüm, testleri derlemenin var olup olmamasından bağımsız yapmak oldu. `tests/conftest.py` her testte `ADA_FRONTEND_DIST`'i olmayan bir klasöre yönlendirir. Üretim modunu sınayan `test_frontend.py` ise sahte bir dist klasörü kurar.

## Başlatıcı (`Baslat.bat` → `scripts/start.ps1`)

`Baslat.bat` yalnız iki iş yapar: kendi klasörüne geçer (`cd /d "%~dp0"`) ve PowerShell betiğini çağırır. Asıl iş `start.ps1`'dedir:

1. `backend\.venv` yoksa kurulum komutunu yazıp çıkar.
2. `Test-DistStale` derlemenin eski olup olmadığına bakar: `frontend/src` içindeki bir dosya ya da Laboratuvar'ın gösterdiği `experiments.csv`, `dist/index.html`'den yeniyse derleme eskidir. npm varsa yeniden derler (~2 sn).
3. `Test-Url` ile Ollama'nın `/api/version` adresini yoklar; kapalıysa `ollama serve`'ü gizli pencerede başlatıp 20 saniye bekler.
4. Uygulama bu portta zaten açıksa yalnız tarayıcıyı açar. Port başka bir programdaysa o programın PID'ini söyler.
5. `Start-Process -NoNewWindow` ile uvicorn'u **aynı pencerede** başlatır, `/api/health` 200 dönene kadar bekler, tarayıcıyı açar ve `WaitForExit()` ile sunucu kapanana kadar bekler. Pencere kapanınca sunucu da kapanır; ayrıca bir "durdur" düğmesi gerekmez.

Bir hata ve dersi: PowerShell 5.1'de `$ErrorActionPreference = "Stop"` varken, dış bir programın stderr'e yazdığı her satır hata sayılır. Vite derleme bitince stderr'e "paket büyük" uyarısı yazıyordu ve betik derleme başarılı olduğu hâlde duruyordu. `Invoke-Npm` fonksiyonu çağrı süresince bu ayarı `Continue` yapar ve başarıya yalnız çıkış koduna bakarak karar verir.

Ölçüm: kısayoldan "Hazır" yazısına 5,6 saniye (hedef ≤ 10 sn).

## Yedekleme (`scripts/backup-data.ps1`)

Veri klasörünün yerini tahmin etmez, uygulamanın kendi ayarından sorar (`get_settings().data_dir`). Böylece `.env`'de başka bir klasör yazılıysa yine doğru yer yedeklenir. Uygulama açıkken veritabanına yazılıyor olabilir; yarım bir kopya almamak için betik bu durumda durur (`-Force` ile geçilebilir). Çıktı `backups\ada-data-<tarih>.zip`. Geri yükleme adımları betiğin başındaki yorumda.

## v1'in emekliliği

`Kod/`, `.streamlit/` ve `requirements.txt` depodan silindi. Kaybolmadılar; `git checkout v1-streamlit` ile o günkü hâl geri gelir. `Veri/` klasöründeki test setleri ve ölçümler zaten Faz 2'de `eval/` altına kopyalanmıştı. Silmeden önce her dosyanın içerik özeti (hash) `eval/` altındaki kopyasıyla karşılaştırıldı. Git'te olmayan kişisel veri (eski kütüphane, sohbetler, sorgu kayıtları) silinmedi, `data/v1-arsiv/` klasörüne taşındı. Taşıma öncesi ve sonrası 11 dosyanın SHA-256 özeti aynı çıktı. `Notlar/` artık `docs/archive/v1/`, logo ise `frontend/public/favicon.ico`.

## Arayüz cilası (provadan sonra, PLAN K-27)

Prova sırasında arayüzde düzeltilecek yerler çıktı. Üç ders:

- **İki tür cam:** Büyük yüzeyler (kenar menüsü, üst çubuk, yazı kutusu) satıcının WebGL camıyla çizilir. Düğme, baloncuk, kart gibi çok sayıdaki küçük öğe ise `frontend/src/styles/glass.css` dosyasındaki sade CSS ile cam görünür (`backdrop-filter: blur(...)`, üst kenarda ışık, hafif gölge). Her küçük öğeye WebGL açmak tarayıcıyı yorar; CSS aynı görünümü bedavaya verir.
- **Akıcı yazım (`features/chat/useSmoothText.ts`):** Model cevabı parça parça gönderir. Bu küçük kanca, ekrandaki metni her karede (saniyede ~60 kez) birkaç harf ilerletir. Geride çok harf birikirse daha hızlı ilerler, yani hiç gecikmez. Kısaca: "gelen metni hemen basma, kare kare aç".
- **Görünmez menü hatası:** Kenar menüsündeki ⋯ menüsü açılıyordu ama görünmüyordu. Satıcı bileşeni, cam açılma animasyonunu kendi düğmesine bağlıyor; biz `asChild` ile kendi düğmemizi vermiştik, animasyon hiç başlamadı ve liste saydam kaldı. Ders: hazır bir bileşenin belgelenmiş kullanım biçiminin dışına çıkınca gözle denemek şart. Test geçse de ekranda görünmeyen bir şey olabilir.

## Jüri sorarsa

- **"Uygulamayı nasıl çalıştırıyorsun?"** Tek bir Python süreci: FastAPI hem API'yi hem derlenmiş arayüzü 8000 portundan sunar. Node.js yalnız derleme için gerekli.
- **"Sayfayı yenileyince neden 404 almıyorsun?"** API dışındaki her adres `index.html`'i döndürür; adresi tarayıcıdaki yönlendirici çözer.
- **"Eski sürüm nerede?"** `v1-streamlit` etiketinde; verisi `data/v1-arsiv`'de; v2'ye `python -m app.cli migrate-v1` komutuyla taşındı.
