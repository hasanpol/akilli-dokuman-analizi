# Tez skill'leri: kurulum ve kullanım düzeni

Tezin yazımında (F19.2) hangi skill'in ne zaman ve hangi sınırlarla kullanılacağını anlatır. Kurulum ve denemeler 27 Aralık 2026'da yapıldı. Tezin konusu ve sayıları burada değil, [`TEZ_FAZLARI.md`](TEZ_FAZLARI.md) dosyasındadır.

## 1. Her skill'den önce gelen kurallar

Bir skill'in talimatı bunlarla çelişirse **buradaki kural geçerlidir.** Öncelik sırası: danışman → fakülte kılavuzu → `TEZ_FAZLARI.md` → bu dosya → skill.

1. Tez konuları ve proje sayıları yalnız `TEZ_FAZLARI.md` çerçevesinden alınır. PLAN, ILERLEME, walkthrough ve eski sonuç dosyalarından kendiliğinden konu ya da sayı seçilmez.
2. Akademik kaynaklar ayrıca araştırılır ve tek tek doğrulanır. "Kaynak var" ile "kaynak bu cümleyi destekliyor" ayrı denetimlerdir; ikincisi için kaynağın kendisi okunur.
3. Mevzuat testinin son koşusundaki **yazar puanı** ile 63 soruluk ve çok biçimli setlerdeki **model puanı** ayrı tutulur. Ön puan da yazar puanı gibi anlatılmaz.
4. Puan, doğruluk yüzdesi, korelasyon ve uyum aynı şey değildir. 71,1 bir ortalama puandır, "%71 doğru" diye yazılmaz. Pearson 0,94 sıralamanın benzediğini gösterir, uyumu göstermez; κ 0,41 ile birlikte ve yalnız 24 soru için verilir.
5. Farklı koşullarda yapılan ölçümler karşılaştırılırken sınırlılıkları da yazılır (`TEZ_FAZLARI.md` §4, §5, §6).
6. Kaynak, deney, sonuç, DOI, sayfa numarası uydurulmaz. Eksik bilgi `[EKSİK: …]` diye işaretlenir.
7. Üniversite kılavuzu ve danışman talepleri esas alınır.
8. Yapay zekâ desteği gizlenmez. Beyan `TEZ_FAZLARI.md` §7'deki taslağa göre yazılır.
9. Tez metni, proje dosyaları ve kişisel bilgiler dış hizmete gönderilmez. Kaynak sorgularında yalnız arama terimi, eser adı ve DOI gider; e-posta parametreleri boş bırakılır.

## 2. Kurulan skill'ler

Hepsi proje kapsamında, `C:\Bitirmeprojesi\.claude\skills\<ad>` klasöründe. Klasör git dışıdır (K-28, K-62). Hiçbiri ücretli hesap ya da API anahtarı istemeden kullanılır.

| Skill | Kaynak ve sabitlenen commit | Lisans | Tezdeki işi |
|---|---|---|---|
| `literature-review` 1.11 | [K-Dense-AI/scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills) `e4e38c1` | MIT | Tarama planı, arama kaydı, çalışmaları yöntem, bulgu ve sınırlılıkla karşılaştırma |
| `citation-management` 2.3 | aynı depo, `e4e38c1` | MIT | OpenAlex'te arama, DOI/arXiv'den künye, BibTeX, atıf ile kaynakça eşleşmesi |
| `alterlab-citation-verifier` 1.3.0 | [AlterLab-IEU/AlterLab-Academic-Skills](https://github.com/AlterLab-IEU/AlterLab-Academic-Skills) `ef837de` | MIT | Kaynağın varlığı, yanlış DOI, geri çekilme kaydı, iddia ile özetin ilk karşılaştırması |
| `bachelor-thesis-writing` 0.5.0 | [hungdn1701/bachelor-thesis-skill](https://github.com/hungdn1701/bachelor-thesis-skill) `42b37cb` | CC BY 4.0 | Bölüm yazımı, sayı–kaynak kaydı, terim listesi, şekil kuralları |
| `bachelor-thesis-review` 0.5.0 | aynı depo, `42b37cb` | CC BY 4.0, betik MIT | Dürüstlük, mantık, yapı, biçim ve anlatım denetimi; savunma provası |
| `turkish-anti-ai-skill` 1.1.0 | [yucezerey/turkish-anti-ai-skill](https://github.com/yucezerey/turkish-anti-ai-skill) `2abf2ff` | MIT | Türkçe akademik anlatım, çeviri kokusu, TDK yazımı |
| `drawio` | [jgraph/drawio-mcp](https://github.com/jgraph/drawio-mcp) (draw.io'nun kendi deposu) `333be57` | AGPL-3.0 | Düzenlenebilir mimari, işlem hattı ve veri akışı şekilleri |
| `scientific-visualization` 1.4 | K-Dense-AI, `e4e38c1` | MIT | Onaylı sonuçlardan baskı kalitesinde grafik |
| `scientific-critical-thinking` 1.5 | K-Dense-AI, `e4e38c1` | MIT | Deney yöntemi, istatistik yorumu ve desteklenmeyen çıkarımların denetimi |

**Zaten kurulu olup kullanılacaklar** (yeniden kurulmadı): `anthropic-skills:docx` (Word), `anthropic-skills:pdf` (PDF), `anthropic-skills:xlsx`, `dataviz` (grafik türü seçimi), `find-skills`.

### Yardımcı ortam

- Python: `.claude\tez-venv` (uygulamanın `backend\.venv` ortamından ayrı). İçinde `requests`, `matplotlib`, `pillow`, `pypdf`, `python-docx`, `pymupdf`, `defusedxml`. Kesin sürümler: `.claude\tez-araclari\requirements.txt`.
- `.claude\tez-araclari\word-pdf.ps1 -Docx <tam yol> -Pdf <tam yol>`: Word'de alanları ve listeleri günceller, **Word dosyasını kaydeder**, PDF verir.
- `.claude\tez-araclari\drawio_html.py <giriş.drawio> <çıkış.html>`: şekli yerel Chrome'da çizilecek sayfaya çevirir; görüntü Chrome'un `--headless=new --force-device-scale-factor=3 --screenshot` seçenekleriyle alınır. Çizim kodu `viewer.diagrams.net`'ten iner, şekil dışarı gönderilmez.
- Bilgisayarda olanlar: Microsoft Word, Chrome, Node.js. Olmayanlar: LibreOffice, Pandoc, Poppler, LaTeX, draw.io masaüstü.

Betikler çalıştırılırken `PYTHONUTF8=1` ayarlanır; yoksa Türkçe Windows'ta karakter hatası çıkabilir.

## 3. Doğrulama

Üç durum ayrı ayrı denetlendi:

- **Kuruldu:** dokuz klasörün tamamı, kurulumdan önce incelenen commit'teki dosyalarla bire bir aynı.
- **Claude Code görüyor:** projede yeni açılan bir Claude Code oturumunun (2.1.358) listesinde dokuzu da var. Kurulumun yapıldığı oturum görmedi; **yeni oturum açmak gerekir.**
- **İşlevi denendi:** aşağıdaki tablo. Denemeler geçici klasörde, uydurma verilerle yapıldı; tez metni yazılmadı.

| Skill | Denenen | Sonuç | Denenmeyen |
|---|---|---|---|
| `citation-management` | OpenAlex araması; DOI ve arXiv'den BibTeX; DOI denetimi; metindeki atıf ile kaynakçanın eşleşmesi | Çalıştı. Kaynakçada olmayan atfı ve metinde geçmeyen kaynağı buldu | Google Scholar araması (`scholarly` kurulmadı) |
| `alterlab-citation-verifier` | 2 gerçek, 1 yanlış DOI'li, 1 uydurma kayıt | Dördünü de doğru ayırdı | – |
| aynı skill, iddia denetimi | 6 iddia–kaynak çifti (3 kaynak) | Betik çalıştı ama **hiçbirinde karar vermedi**: ikisinin özeti açık dizinlerde yok, üçüncüsünde çekimser kaldı | Model kullanan kip |
| `literature-review` | DOI kaydı denetimi | Çalıştı, sahte DOI'yi ayırdı | Baştan sona tarama; ücretli arama ve yapay zekâyla şekil üretme (kullanılmayacak) |
| `drawio` | Türkçe etiketli 7 kutuluk akış → `.drawio` → PNG | Çalıştı, karakterler ve oklar doğru | SVG/PDF dışa aktarımı (draw.io masaüstü ister) |
| `scientific-visualization` | Uydurma veriyle PDF, PNG ve SVG; çözünürlük ve palet denetimi | Çalıştı | – |
| `bachelor-thesis-review` | Denetim betiği, deneme belgesinde | Çalıştı; bilerek yanlış verilen kenar boşluğu ve yazı boyutunu buldu | Beş aşamalı denetimin tamamı |
| `bachelor-thesis-writing` | Dosyaları okundu | Yönerge skill'i | Bölüm yazımı (tez yazımı başlamadı) |
| `turkish-anti-ai-skill` | Dosyaları okundu | Yönerge skill'i | Metin denetimi |
| `scientific-critical-thinking` | Dosyaları okundu | Yönerge skill'i | Sonuç denetimi |
| `docx` + Word + PyMuPDF | Kılavuz ölçülerinde 3 sayfalık deneme: içindekiler, şekil ve çizelge listeleri, çapraz başvuru, Roma ve Arap sayfa numaraları, PDF, sayfa görüntüsü | Çalıştı; şema denetimi geçti, Türkçe karakterler doğru | Uzun belge, kapak, 5 cm üst boşluklu bölüm sayfası |

### Güvenlik

skills.sh'taki otomatik denetimler ve dosyaların kendisi incelendi. Gizli karakter, kabuk indirmesi ya da beklenmeyen ağ adresi bulunmadı. Snyk bazı skill'lere "Fail" veriyor; gerekçeleri isteğe bağlı API anahtarı, dış metin okuma, uzaktan yüklenen çizim kodu ve aşağıdaki atıf isteği. Üçüncü taraf skill'ler güncellenmeden önce yeniden incelenir; `npx skills update` kendiliğinden çalıştırılmaz.

## 4. Hangi aşamada hangi skill

Sıra: literatür araştırması → kaynak doğrulama → bölüm yazımı → şekil ve tablolar → akademik denetim → belge düzeni → PDF kontrolü.

| Aşama | Skill | Çıktı |
|---|---|---|
| 1. Literatür araştırması | `literature-review`, `citation-management` | Arama kaydı, karşılaştırma tablosu, aday `.bib` |
| 2. Kaynak doğrulama | `alterlab-citation-verifier`, sonra kaynağın kendisi | Doğrulanmış `.bib`; her iddia için kaynağın ilgili yeri |
| 3. Bölüm yazımı | `bachelor-thesis-writing`, ardından `turkish-anti-ai-skill` (akademik düzey) | Bölüm metni, sayı kaydı, terim listesi |
| 4. Şekil ve tablolar | `drawio`, `scientific-visualization` (gerekirse `dataviz`) | `.drawio` kaynağı ve görüntüsü, grafik ve betiği |
| 5. Akademik denetim | `bachelor-thesis-review`, `scientific-critical-thinking` | Bulgu listesi. Metni yazan oturumdan **ayrı** bir oturumda yapılır |
| 6. Belge düzeni | `docx`, `word-pdf.ps1` | Word dosyası |
| 7. PDF kontrolü | `pdf`, `bachelor-thesis-review` biçim denetimi, sayfa görüntülerine bakma | Son PDF |

## 5. Skill talimatlarından ayrıldığımız yerler

- **`docs/plan.md` tuzağı.** `bachelor-thesis-writing`, varsa `docs/plan.md` dosyasını tez planı sayar. Windows bunu `docs/PLAN.md` ile aynı dosya görür, oysa tez o dosyadan yazılmaz. Bu yüzden skill'in kökü proje kökü değil **`docs/tez/calisma/`** olur; `.thesis/`, `evidence/` ve `docs/` klasörleri orada açılır. Plan yerine `TEZ_FAZLARI.md` okunur.
- **Sayının kaynağı.** Aynı skill sayılarda önce koda bakar. Bizde sayı `TEZ_FAZLARI.md`'den gelir (`claims.csv` içinde `../TEZ_FAZLARI.md`); kod yalnız doğrulama içindir. Çelişki bulunursa Hasan'a bildirilir, tez planı kendiliğinden değiştirilmez.
- **Denetim betiğinin dili.** `check_thesis.py` Vietnamca ve İngilizce için yazıldı. Kenar boşluğu, yazı boyutu ve sayı kaydı denetimi işe yarar; "Şekil", "Çizelge" ve Türkçe bölüm adlarını tanımaz. Şekil ve çizelge denetimi gözle yapılır.
- **`turkish-anti-ai-skill` dil kalitesi içindir,** yapay zekâ desteğini gizlemek için değil. Yalnız akademik düzeyi ve TDK kuralları kullanılır; cümle uzunluğu çeşitliliği (CoV) hedefi uygulanmaz.
- **Kendi makalesine atıf isteği.** K-Dense skill'leri kendi makalelerinin kaynakçaya eklenmesini ister. Kendiliğinden eklenmez; karar Hasan'ındır.
- **İddia denetimi.** `claim_faithfulness.py` yalnız özete bakar ve çoğu zaman karar vermez. Karar, kaynak okunarak verilir.

## 6. Fakülte kılavuzu

Hasan verdi: "Ç.Ü. Mühendislik Fakültesi Bitirme Ödevi/Graduation Thesis Dersi ile İlgili İlkeler" (12.01.2022, 10 sayfa). Dosya depoya konmadı. Yazım kurallarının özeti:

| Konu | Kural |
|---|---|
| Araç | "Microsoft Word veya benzeri bir yazılım" |
| Sayfa | A4; üst, alt ve sol 3 cm, sağ 2 cm; ana bölümün ilk sayfasında üst boşluk 5 cm |
| Yazı | 12 pt Arial ya da Times New Roman; metin 1,5, açıklama ve alıntılar 1 satır aralığı; paragraflar arasında boşluk yok |
| Başlık | Koyu, sola dayalı, ondalık (en çok 4 basamak); ana bölüm tamamı büyük harf, alt başlıkta her kelimenin ilk harfi büyük; ana bölüm yeni sayfadan başlar |
| Sayfa numarası | Girişe kadar Roma, sağ üst; girişten sonra Arap, sağ alt |
| Anlatım | Üçüncü şahıs, kısa ve öz cümle |
| Özet | En çok bir sayfa; çizelge, şekil, **kısaltma** ve dipnot yok |
| Sıra | Öz, simgeler ve kısaltmalar, çizelge, resim ve şekil listeleri, Giriş, konu bölümleri, Sonuç ve Tartışma, Kaynaklar, Teşekkür, Özgeçmiş, Ekler |
| Atıf | Metinde `[8]`; listede `1. SAWYER, R.F. (1986), "…", Dergi, 39 (12), 345-347.` |
| Teslim | Önce 3 ciltsiz, düzeltmelerden sonra 4 ciltli nüsha; en çok 10 dakikalık sunum |

**Word önerilir** ama kesinleşmedi: kılavuz başka yazılımı yasaklamıyor, son söz danışmanındır.

### Tez planıyla karşılaştırınca netleşmesi gerekenler

`TEZ_FAZLARI.md` değiştirilmedi. Yazımdan önce karar gerekir:

1. Plan son bölüme "Tartışma ve sonuç", kılavuz "Sonuç ve Tartışma" diyor. Plan §3'e göre kılavuz geçerli.
2. Kılavuz "tablo" yerine "çizelge" diyor; tez boyunca tek terim kullanılmalı.
3. Özette kısaltma yasak: RAG, OCR ve BM25 özette açık adıyla yazılmalı.
4. Kılavuzda yapay zekâ beyanının ve İngilizce özetin yeri yazmıyor. Danışmana sorulmalı.
5. Kılavuz fotoğrafı şekil sayıyor ama örneğinde ayrıca "Resim Listesi" var. Ekran görüntülerinin hangi listeye gireceği sorulmalı.
6. Kılavuz 2022 tarihli. Hâlâ geçerli olup olmadığı ve bölümün ayrı Word şablonu bulunup bulunmadığı sorulmalı.

## 7. Uygun skill bulunamayan işler

| İş | Ne yapılacak |
|---|---|
| Recall@k ve MRR'ın açıklanması | Tezde kullanılabilecek bir skill çıkmadı. Tanımlar literatürden doğrulanır, hesap `eval/` kodundan okunur |
| Fakültenin kaynakça biçimi | Standart bir stil değil. Doğrulanmış `.bib` kayıtları kılavuzdaki biçime göre yazılır ve elle denetlenir |
| Türkçe bitirme tezine özel skill | Bulunamadı. Genel tez skill'i, Türkçe anlatım skill'i ve kılavuz birlikte kullanılır |
| Özet ile abstract'ın anlam uyumu | Ayrı skill yok. İki metin cümle cümle karşılaştırılır |

## 8. İncelenip kurulmayanlar

| Aday | Neden |
|---|---|
| K-Dense `scientific-writing` | İşe uygundu, ama skills.sh'taki Gen denetimi iki dosyasını zararlı diye işaretliyor. Yanlış alarm olabilir; doğrulanamadığı için kurulmadı |
| `agents365-ai/drawio-skill` | Lisansı Claude ile kullanımı kısıtlıyor ("MIT + NO CLAUDE") |
| `alterlab-tr-academic-style` | Türkçe APA 7 ve TR Dizin için; kılavuz numaralı atıf istiyor |
| `alterlab-yok-tez` | Bir dış bağlayıcı ister. YÖK tezleri taranacaksa yeniden düşünülür |
| `PHY041/check-citations` | `alterlab-citation-verifier` aynı işi daha ayrıntılı yapıyor |
| K-Dense `peer-review`, `statistical-analysis` | Dergi hakemliği ve istatistik testi seçimi için; bizim işimizi seçilenler karşılıyor |
| `stats-reporting-audit` | Biyoloji deneylerine göre yazılmış |
| LaTeX skill'leri | Kılavuz Word'ü anıyor, bilgisayarda LaTeX yok |

## 9. Yeniden kurma

`.claude/` git dışında olduğu için başka bilgisayarda yeniden kurulur. Komutlar güncel sürümü getirir; §2'deki commit'le karşılaştırılır.

```powershell
npx skills add K-Dense-AI/scientific-agent-skills -s literature-review citation-management scientific-critical-thinking scientific-visualization -a claude-code -p --copy
npx skills add hungdn1701/bachelor-thesis-skill -s bachelor-thesis-writing bachelor-thesis-review -a claude-code -p --copy
npx skills add AlterLab-IEU/AlterLab-Academic-Skills -s alterlab-citation-verifier -a claude-code -p --copy
npx skills add jgraph/drawio-mcp -s drawio -a claude-code -p --copy
npx skills add https://github.com/yucezerey/turkish-anti-ai-skill/tree/main/skills/turkish-anti-ai-skill -a claude-code -p --copy
py -3.13 -m venv .claude\tez-venv
.claude\tez-venv\Scripts\python.exe -m pip install requests==2.34.2 matplotlib==3.11.2 pillow==12.3.0 pypdf==6.19.0 python-docx==1.2.0 pymupdf==2.3 defusedxml==0.7.1
```
