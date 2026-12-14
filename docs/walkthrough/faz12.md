# Faz 12: Arayüz ve jüri vitrini

Faz 11 uygulamayı hızlandırdı. Faz 12 ise kullanıcının ekranda gördüğünü düzenledi. Amaç süs değil; jüri önünde ve günlük kullanımda üç sorunun cevabını kolaylaştırmak:

1. **Bu cevap nereden geldi?** (kaynak paneli, kaynak kartları)
2. **Hangi dokümanla konuşuyorum?** (kapsam tek yerde)
3. **Sistem ne kadar iyi?** (Laboratuvar'daki ölçüm panosu)

Bütün değişiklikler `frontend/src/` altında. Backend'e yalnız bir uç nokta eklendi: doküman kartı için küçük resim.

## 1. Kaynak paneli (F12.1): `features/sources/`

Eskiden bir atfa tıklamak PDF'i yeni bir sekmede açıyordu. Kullanıcı sohbetten kopuyordu. Şimdi sağda bir panel açılıyor: üstte modele giden parça (alıntı), altta PDF'in o sayfası.

Panelin durumu küçük bir **zustand** deposunda (`viewerStore.ts`):

```ts
export const useSourceViewer = create<ViewerState>((set) => ({
  sources: [],
  index: 0,
  open: (sources, index) => set({ sources, index }),
  select: (index) => set((s) => ({ index: Math.max(0, Math.min(index, s.sources.length - 1)) })),
  close: () => set({ sources: [], index: 0 }),
}));
```

"Depo", birçok bileşenin ortak kullandığı bir değişken gibi düşünülebilir. Atfı çizen bileşen `open()` çağırır, paneli çizen bileşen (`SourceViewer.tsx`) `sources` ve `index`'i okur. İkisi birbirini tanımak zorunda değildir. Kabuk (`AppShell.tsx`) panel açıkken `data-viewer` niteliğini koyar; CSS bu niteliğe bakıp ekranı ikiye böler.

`viewerLinkHandler()` küçük ama önemli bir ayrıntı: Ctrl ile ya da orta tuşla tıklanırsa hiçbir şey yapmaz ve tarayıcı bağlantıyı eskisi gibi yeni sekmede açar. Yeni davranış, eski alışkanlığı bozmuyor.

PDF'i göstermek için ayrı bir kütüphane (pdf.js) eklenmedi. Tarayıcının kendi PDF görüntüleyicisi bir `iframe` içinde `#page=N` adresiyle açılıyor (K-39). Sayfaya gitme, yakınlaştırma ve arama böylece zaten var; ilk yüklenen JavaScript de büyümüyor.

## 2. Kaynak kartları ve atıf parlaması (F12.2): `SourcesPanel.tsx`, `MessageView.tsx`

Cevabın altında artık iki şey var:

- **Kanıt şeridi:** hangi model, kaç kaynak, ilk kelime ne zaman geldi, toplam süre.
- **Kaynak kartları:** her kartta doküman türünün simgesi, sayfa, alıntının başı ve bir skor çubuğu. Ham arama ayrıntısı "Arama ayrıntısı" altında kapalı duruyor.

**Parlama:** fare metindeki `[2]` atfının üstüne gelince 2 numaralı kart, karta gelince de metindeki `[2]` vurgulanır. İki bileşenin aynı bilgiyi paylaşması için React'in **context** özelliği kullanıldı (`GlowContext`). Bir bileşen ağacının tepesine bir değer konur, ağacın içindeki her bileşen `useContext` ile onu okuyabilir.

Burada bir hata ayıklama dersi var. İlk sürümde vurgulama değişince Markdown metni baştan çiziliyor, klavye odağı kayboluyordu. Çözüm: Markdown'a verilen bileşen listesini `useMemo` ile sabitlemek, değişen parlama bilgisini de context'ten okumak. Böylece yalnız vurgu değişiyor, metin yeniden kurulmuyor.

## 3. Kapsam tek yerde (F12.3)

Eskiden hangi dokümanla konuşulacağı iki yerden seçilebiliyordu: kenar menüsündeki onay kutuları ve yazı kutusu. İki yer, "neden bu dokümana cevap vermiyor?" karışıklığı demekti. Şimdi:

- Kenar menüsündeki **kütüphane** yalnız bir gezinme listesi. Satıra tıklamak dokümanı açar; menüde "Bu dokümanla sohbet et" var.
- Kapsam yalnız yazı kutusunun üstündeki **çiplerle** seçilir. Her seçili doküman bir çip (× ile çıkar). Hiçbiri seçili değilse "Genel sohbet: bütün kütüphane" yazar.

`Sidebar.tsx`'ten kapsam mantığı tamamen çıktı. İyi bir yeniden düzenlemenin işareti: kod eklemekten çok kod silindi.

## 4. Boş sohbet ve adım adım durum (F12.4)

`EmptyChat.tsx` üç durumu ayırır:

- kütüphane boşsa büyük bir bırakma alanı (dosya pencerenin herhangi bir yerine bırakılabilir);
- kapsam boşsa son dokümanlardan hızlı seçim;
- kapsam seçiliyse hazır öneri kartları ("Bu dokümanı kısaca özetle." vb.). Karta tıklamak soruyu sorar.

Cevap beklenirken artık yalnız "Cevap hazırlanıyor…" yazmıyor. `useChatStream` sunucudan gelen olaylara bakıp bir **aşama** tutuyor: `meta` olayı gelince "4 parça bulundu", ilk `token` gelince "yazıyor". `StreamSteps` bunu üç adımlı bir şerit olarak gösterir. Kullanıcı sistemin takılmadığını, çalıştığını görür.

## 5. Dokümanlar ızgarası ve bölünmüş ayrıntı (F12.5)

**Küçük resim (backend):** `FileStore.thumbnail()` önizleme PDF'inin ilk sayfasını PyMuPDF ile 320 piksel genişliğinde bir PNG'ye çizer. Resim ilk istendiğinde üretilir ve `<id>.thumb.png` olarak saklanır. Doküman kimliği dosyanın içeriğinden hesaplanan bir parmak izi olduğu için resim hiç eskimez; bu yüzden tarayıcıya "bir gün sakla" denir (`Cache-Control`). Doküman silinince `<id>.*` dosyalarının hepsiyle birlikte o da silinir.

**Kartlar:** `DocumentCard.tsx`: küçük resim, tür, sayfa sayısı, Faz 11'deki önden analizin rozeti ("Analiz hazır" ya da "hazırlanıyor…") ve birincil eylem "Sohbete başla".

**Bölünmüş görünüm:** `useMediaQuery("(min-width: 1100px)")` kancası pencere genişliğini dinler. Geniş ekranda doküman ayrıntısı solda önizleme, sağda sekmeler olarak açılır; analizdeki `(s. 5)` atfına tıklamak soldaki önizlemeyi 5. sayfaya götürür. Dar ekranda eski sekme düzeni kalır.

**Analiz paneli:** rapor `## Özet`, `## Ana konular` gibi başlıklarından bölünüp kartlara dizilir (`splitSections`), "Raporu indir" Markdown dosyası verir.

## 6. Laboratuvar ve ölçüm panosu (F12.6)

Laboratuvar üç alt sekmeye ayrıldı: **Arama denemesi**, **İstem**, **Ölçümler**.

Arama denemesinde yöntemler (dense, BM25, hibrit, MMR) yan yana sütunlarda. Birden çok yöntemin bulduğu aynı parça aynı renkle işaretlenir. `sharedChunkColors()` bunu basit bir sayımla yapar: her parça kimliğinin kaç yöntemde geçtiğini sayar, birden fazlaysa ona sıradaki rengi verir.

**Ölçümler** sekmesi projenin karnesi: kalite kapıları (Q1–Q12) ve hız hedefleri (H1–H8) kartlar hâlinde (`gates.ts`), altında da deneylerin Recall@1 ve Recall@4 grafiği. Grafik ayrı bir grafik kütüphanesi olmadan, düz SVG ile çizildi. Renkleri koyu temada bir renk körlüğü doğrulayıcısından geçirildi. Her çubuğun üstüne gelince değerler görünür; aynı sayıların tablosu da hemen altta.

Bu fazın bütün eklemelerine rağmen ilk yüklenen JavaScript 271 KB (gzip) ve 300 KB bütçenin altında kaldı. Sayfalar ayrı dosyalara bölünüp ihtiyaç olunca yükleniyor (`lazy`).

## 7. Cila ve erişilebilirlik (F12.7)

- **Tek uyarı bileşeni (`components/ui/Banner.tsx`):** bilgi, uyarı ve hata aynı görünür. Hata `role="alert"` taşır, ekran okuyucu hemen okur; diğerleri `role="status"`. Her tonun kendi simgesi var: renk tek başına anlam taşımıyor.
- **Komut paleti (`CommandPalette.tsx`, Ctrl+K):** tek kutudan yeni sohbet, sayfalar, sohbetler ve dokümanlar. Arama Türkçeye göre yapılır: `fold()` büyük-küçük harfi ve aksanları siler, noktasız "ı"yı "i" sayar. Böylece "IZIN" yazan da "izin.pdf"i bulur. Palet tarayıcının yerel `<dialog>` öğesiyle açılır; odak pencerenin içinde kalır ve kapanınca eski yerine döner.
- **Segmentli cevap modu:** "Kaynağa sadık / Yorumlu" bir ARIA radyo grubu. Denetimde bir eksik bulundu ve düzeltildi: radyo grubunda Tab yalnız seçili düğmeye gelmeli, seçenekler arasında ok tuşlarıyla geçilmeli. `tabIndex` ve `onKeyDown` eklendi, testi yazıldı.

## Doğrulama

- Her adımın testleri: kaynak paneli, kartlar ve parlama, kütüphane, boş sohbet, doküman kartı, analiz bölümleri, ölçüm panosu, komut paleti, klavye. Toplam 68 arayüz testi, 359 backend testi; `check.ps1` 8/8.
- Küçük resim uç noktası gerçek uygulamada kısa bir HTTP turuyla denendi (Word yüklendi, resim doğru çizildi).
- Gözle ve ekran okuyucuyla yapılacak tur `docs/Demo_Senaryosu.md` sonundaki "v2.3 için yeni maddeler" listesinde, provada işaretlenecek.

**Commit notu:** bazı adımlar aynı dosyalarda iç içe geçtiği için birlikte commit'lendi (F12.1–F12.2, F12.3–F12.4). Böylece her commit kendi başına derlenebiliyor; ayrıntı `docs/ILERLEME.md` günlüğünde.
