# Akıllı Doküman Analizi (RAG)

Çukurova Üniversitesi Endüstri Mühendisliği bitirme projesi – Hasan PÖL (2023238064)

PDF dokümanlarını yükleyip onlara Türkçe soru sorabildiğin, tamamen **kendi bilgisayarında** (internetsiz, ücretsiz) çalışan bir soru-cevap uygulaması. Cevaplar dokümandaki parçalara dayanır ve her cevabın altında hangi dosyanın hangi sayfasından geldiği yazar.

**RAG (Retrieval-Augmented Generation, getirme destekli üretim):** Soruya en yakın doküman parçaları önce bulunur (getirme), sonra bu parçalar soruyla birlikte dil modeline verilir ve model cevabı bu parçalara bakarak yazar (üretim).

## Nasıl çalışır (kısaca)

1. **PDF okuma:** PyMuPDF her sayfanın metnini çıkarır.
2. **Parçalama:** Metin 500 karakterlik parçalara bölünür (art arda iki parça 50 karakter ortak).
3. **Embedding:** Her parça `embeddinggemma` modeliyle bir sayı dizisine (vektöre) çevrilir. Anlamca yakın metinlerin vektörleri de yakındır.
4. **Kütüphane:** Vektörler Chroma veritabanına (`Veri\vektor_db`) kaydedilir; uygulama kapanıp açılınca PDF'ler yeniden işlenmez.
5. **Arama:** Soru da vektöre çevrilir, en yakın 4 parça (k=4) getirilir.
6. **Cevap:** Parçalar, son 3 soru-cevap ve soru `ministral-3:3b` (ya da 8b) modeline gider. Bilgi parçalarda yoksa model "Bu bilgi dokümanda yok." der.

Ayarların neden böyle seçildiği Faz 5 deneylerinde (`Veri\deneyler.csv`) ölçülmüştür.

## Gereksinimler

| Gereken | Sürüm / not |
|---|---|
| İşletim sistemi | Windows 10/11 (64 bit) |
| Python | 3.13 (python.org'dan; kurulumda "Add python.exe to PATH" işaretlenmeli) |
| Ollama | 0.40 veya üstü (ollama.com) – dil modellerini yerelde çalıştıran program |
| Git | İsteğe bağlı (projeyi kopyalamak için; klasörü zip olarak da kopyalayabilirsin) |
| Bellek | En az 16 GB RAM önerilir. NVIDIA ekran kartı (6 GB+) cevapları hızlandırır, şart değil |
| Disk | Modeller için ~10 GB, Python kütüphaneleri için ~2 GB |

Kullanılan Ollama modelleri:

| Model | Görevi | Boyut |
|---|---|---|
| `ministral-3:3b` | Cevap yazan dil modeli (varsayılan, hızlı) | 3,0 GB |
| `ministral-3:8b` | Daha doğru ama ~5 kat yavaş dil modeli (isteğe bağlı) | 6,0 GB |
| `embeddinggemma` | Metni vektöre çeviren model | 0,6 GB |

## Kurulum (ilk kez, bir kere yapılır)

Bütün komutlar **proje klasöründe** açılmış bir terminalde (PowerShell ya da VS Code terminali) çalıştırılır. Aşağıda klasör `C:\Bitirmeprojesi` varsayıldı; başka bir klasör de olur, ama yolda Türkçe karakter, boşluk ve OneDrive olmaması önerilir.

**1. Projeyi kopyala.** Git ile: `git clone <kaynak> C:\Bitirmeprojesi`. Ya da klasörü olduğu gibi kopyala (`.venv` klasörü kopyalanmaz, aşağıda yeniden kurulur).

**2. Ollama'yı kur ve modelleri indir.** ollama.com'dan Ollama'yı kurup aç (saat yanındaki simgede lama görünür). Sonra:

```
ollama pull ministral-3:3b
ollama pull ministral-3:8b
ollama pull embeddinggemma
```

`ollama list` ile üçünün de listede olduğunu kontrol et. (8B'yi kullanmayacaksan indirmeyebilirsin; uygulama açılışta eksik olduğunu söyler.)

**3. Sanal ortamı (virtual environment) kur.** Sanal ortam, bu projenin kütüphanelerini bilgisayardaki diğer Python işlerinden ayrı tutan klasördür (`.venv`).

```
cd C:\Bitirmeprojesi
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

İkinci komut birkaç dakika sürer. `requirements.txt` kütüphaneleri, projede denenmiş **tam sürümleriyle** kurar (tekrarlanabilirlik). Kurulum testinde 128 paket hatasız kuruldu, `.venv` ~850 MB tuttu; internet hızına göre 5–15 dakika sürer. `requirements.txt` UTF-8 kodlamalı olmalıdır: PowerShell'de `pip freeze > requirements.txt` dosyayı UTF-16 yazar, güncellemek gerekirse VS Code'da Claude Code'a yaptır. Streamlit 1.68.0'da kalmalıdır: görünüm (CSS) Streamlit'in iç adlarına bağlıdır, sürüm değişirse görünüm bozulabilir.

**4. (İsteğe bağlı) Masaüstü kısayolu.** `Baslat.bat`'a sağ tık → Gönder → Masaüstü (kısayol oluştur). Kısayolun Özellikler'inden simgeyi `Gorseller\cu_logo.ico`, Çalıştır'ı "Simge durumuna küçültülmüş" yap.

## Çalıştırma

- **Kolay yol:** `Baslat.bat`'a (ya da masaüstü kısayoluna) çift tıkla. Tarayıcıda `http://localhost:8501` kendiliğinden açılır. Siyah pencere açık kaldığı sürece uygulama çalışır; kapatınca durur. Yeni bir bilgisayarda ilk açılışta siyah pencere e-posta sorabilir: boş bırakıp Enter'a bas.
- **Geliştirirken:** VS Code terminalinde (proje klasöründe):

```
.venv\Scripts\python.exe -m streamlit run Kod\arayuz.py
```

Önce Ollama açık olmalı. Kapalıysa uygulama üstte kırmızı bir kutuda "Ollama çalışmıyor" der; Ollama'yı açıp sayfayı yenilemek (F5) yeterli.

## Kullanım

1. Alttaki mesaj kutusunun **+** düğmesiyle bir ya da birden çok PDF yükle. İlerleme çubuğu sayfa sayfa ilerler. Aynı PDF ikinci kez işlenmez.
2. Kenar menüsündeki **Kütüphane**'de hangi dokümanlarda arama yapılacağını işaretle (🗑 ile silebilirsin). Hiçbiri işaretli değilse uygulama normal sohbet eder.
3. Soru sor. Cevabın altında kaynak (dosya – sayfa) ve "Kullanılan parçalar" kutusu çıkar.
4. "Bunun faydası ne?" gibi **devam soruları** sorabilirsin; önceki sorular hesaba katılır.
5. Sohbetler `Veri\sohbetler` klasörüne kaydedilir, kenar menüsünden eskilerine dönülebilir.
6. **PDF Metni**, **Parçalar** ve **Arama Denemesi** sekmeleri sistemin içini gösterir (okunan metin, parçalar, bir sorunun hangi parçaları getirdiği).

Taranmış (resim) PDF'lerde metin olmadığı için 0 parça çıkar; OCR bu projenin kapsamında değildir. Şifreli ve bozuk PDF'ler uyarıyla atlanır.

## Testler

| Komut | Ne ölçer |
|---|---|
| `.venv\Scripts\python.exe Kod\test_calistir.py` | 18 soruluk regresyon testi: iki modele sorar, cevap, kaynak sayfa, süre ve hızı `Veri\sonuclar.csv`'ye yazar |
| `.venv\Scripts\python.exe Kod\olcum.py --etiket deneme` | 63 soruluk test setiyle (`Veri\test_seti_v2.csv`) Recall@k ölçümü ve deney kaydı (`Veri\deneyler.csv`) |
| `.venv\Scripts\python.exe Kod\devam_testi.py` | 19 devam sorusunu kütüphanede (`Veri\vektor_db`) arar, sonucu `Veri\devam_sonuclari.csv`'ye yazar; doğru/yanlış puanlaması elle yapılır. Önce arayüzden `deneme.pdf` ve `isg_kanunu_6331.pdf` yüklenmiş olmalı |

`test_calistir.py` kütüphaneyi kullanmaz (dokümanı her seferinde bellekte yeniden işler), bu yüzden temiz kurulumda doğrudan çalışır.

## Klasör yapısı

```
Bitirmeprojesi\
├── Baslat.bat              Uygulamayı açar (çift tık)
├── requirements.txt        Python kütüphaneleri ve sürümleri
├── README.md               Bu dosya
├── .streamlit\config.toml  Tema renkleri
├── Kod\
│   ├── arayuz.py           Streamlit arayüzü (ekran, yükleme, sohbet)
│   ├── rag.py              RAG motoru (okuma, parçalama, kütüphane, arama, istem, hata mesajları)
│   ├── kayit.py            Her soruyu Veri\kayit.csv'ye yazar
│   ├── sohbetler.py        Sohbetleri JSON olarak kaydeder/açar
│   ├── test_calistir.py    Regresyon testi
│   ├── olcum.py            Faz 5 ölçüm betiği (Recall@k, deneyler)
│   └── devam_testi.py      Devam sorusu testi
├── Veri\
│   ├── deneme.pdf, isg_kanunu_6331.pdf   Test dokümanları
│   ├── test_seti*.csv, sonuclar*.csv, deneyler.csv, olcumler\   Test setleri ve sonuçlar
│   ├── uc_durumlar\        Bozuk, şifreli, taranmış, 112 sayfalık deneme PDF'leri
│   └── (Git'te yok, kendiliğinden oluşur) vektor_db\, dokumanlar\, sohbetler\, kayit.csv
├── Gorseller\              Logo, simge ve arka plan
└── Notlar\                 Raporlar, plan, durum dosyası, demo senaryosu
```

## Sık karşılaşılan sorunlar

| Belirti | Sebep | Çözüm |
|---|---|---|
| Üstte "Ollama çalışmıyor" | Ollama programı kapalı | Başlat menüsünden Ollama'yı aç, F5 |
| "Şu model(ler) indirilmemiş: …" | Model indirilmemiş | Mesajdaki `ollama pull …` komutunu terminalde çalıştır, bitince F5 |
| Adres 8501 yerine 8502 | Arkada başka bir Streamlit açık | Tüm siyah pencereleri/terminalleri kapat (Ctrl+C), yeniden başlat |
| `'.venv\Scripts\python.exe' is not recognized` | Sanal ortam kurulmamış ya da yanlış klasör | Kurulum 3. adımı proje klasöründe yap |
| Logo/arka plan yok, kütüphane boş | Uygulama proje klasörü dışından başlatılmış | `Baslat.bat` ile ya da proje klasöründen başlat |
| Embedding modelini değiştirdikten sonra saçma sonuçlar | Eski vektörler yeni modelle uyumsuz | `Veri\vektor_db` ve `Veri\dokumanlar` klasörlerini silip PDF'leri yeniden yükle |
