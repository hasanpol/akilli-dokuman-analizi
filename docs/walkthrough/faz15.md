# Faz 15: Sohbet arayüzünün son hâli

Bu fazda yeni bir yetenek eklenmedi. Amaç, cevabı öne almak ve kanıtı bir tık uzağa koymaktı. Backend, arama ve istemler değişmedi.

## 1. Mesajlar neden yazı kutusunun altından görünüyordu? (F15.1)

Eskiden mesajlar ve yazı kutusu **aynı kaydırma kutusunun** içindeydi. Yazı kutusu `position: sticky` ile alta yapışıyordu, ama altında boşluk kalıyordu ve mesajlar o boşluktan geçiyordu. `z-index` artırmak bunu çözmez: sorun hangisinin üstte olduğu değil, mesajların oraya hiç gelmemesi gerektiğidir.

Yeni düzen iki kardeş satırdır:

```
main.page-frame            (kaymaz)
 ├─ div.chat-scroll        (yalnız burası kayar: mesajlar)
 └─ div.chat-dock          (sabit satır: yazı kutusu + uyarı)
```

`chat-scroll` için `flex: 1`, `chat-dock` için `flex: none` yazılır. Yazı kutusu çok satıra çıkınca büyür, mesaj alanı o kadar kısalır. Mesajların alt kenarında kısa bir solma vardır (`mask`).

**React tarafı:** `AppShell` kaydırma kutusunu artık `useRef` ile değil `useState` ile tutuyor. Sohbet sayfası sonradan yüklendiği için (`lazy`) kutu ilk anda yoktur. `useRef` değişince React haber vermez; `useState` değişince bileşen yeniden çizilir ve topbar ile kaydırma kodu kutuya bağlanır.

**`useChatScroll.ts`:** En alttaysan yeni metni izler, yukarı çıktıysan bırakır. `ResizeObserver` hem mesajları hem kutunun kendisini izler. Bir ayrıntı açtığında takip bırakılır, yoksa açtığın kart ekrandan kaçardı. Başka sekmeden dönünce kaldığın yer korunur; eskiden sona atlıyordu.

## 2. Cam cevap modu (F15.2): `components/ui/Segmented.tsx`

Seçim değişince yeşil kapsül, topbar'daki gibi camdan bir mercek olarak kayar. Merceği hazır kütüphane çizer (`GlassLens`), biz yalnız seçenekleri veririz. Aynı WebGL bağlamı kullanıldığı için ekran kartına ek yük gelmez. WebGL yoksa kapsül yerinde renk değiştirir.

## 3. Kenar menüsü (F15.3)

Her bölüm iki parçadır: `side-section__head` (sabit) ve `side-section__list` (kayar). "Dosya ekle" başlık parçasında olduğu için 53 dokümanda da kaybolmaz.

**Yer paylaşımı (F15.9):** İki bölüm `.lists` kutusunun yüksekliğini paylaşır. Kurallar `global.css`'te üç satırdır:

- `.lists > .side-section { max-height: 60% }`: Sohbetler en fazla alanın %60'ı kadar büyür.
- `.library-target { flex: 1 1 var(--library-base) }`: Kütüphane'nin temel boyu 152 px'tir (başlık + iki doküman). Baştaki `1` "artan yeri al" demektir; sohbet azsa boş kalan yer Kütüphane'ye geçer.
- Sohbetler'deki `flex: 0 1000 auto`: ortadaki `1000` "yer daralınca önce sen kısal" demektir. Böylece küçük pencerede de Kütüphane iki dokümanını korur.

Denemek için: `--library-base` değerini 252px yap; Kütüphane büyür, Sohbetler kısalır.

## 4. Kanıt alanı (F15.4): `Evidence.tsx`, `Disclosure.tsx`

Kapalıyken iki satır:

```
[Değerlendirme ▾] │ [2 kaynak ▾] [6] dosya s. 8  [7] dosya s. 9
Ministral 8B · 22,3 sn ▾                  Kopyala  Yeniden üret
```

- **Mavimsi** olan modelin akıl yürütmesidir, **yeşil** olan dokümandaki metindir. Renk farkı iki bilgi türünü ayırır.
- `Disclosure` yumuşak açılan alandır. Yüksekliği JavaScript ile ölçmez; CSS grid satırını `0fr`'den `1fr`'ye geçirir. Kapalıyken `inert` olduğu için Tab tuşu içine girmez.
- Yorumlu modda cevabın sonundaki "Değerlendirme" paragrafını `splitCommentary` ayırır ve ayrı kartta gösterir.

## 5. Ölçümler (gerçek Chrome, 1536×730)

| | Önce | Sonra |
|---|---|---|
| Boş sohbette taşma | 250 px | 0 px |
| Yazı kutusunun altındaki boşluk | 92 px | 40 px (uyarı satırı içinde) |
| Kapalı kanıt alanı | 264 px | 89 px (düğmeler dahil) |
| WebGL bağlamı | 2 | 2 |

## Kendin dene
1. Uzun bir sohbette yazı kutusuna 10 satır yaz: kutu yukarı büyür, son mesaj görünür kalır.
2. `global.css`'te `.chat-scroll` içindeki `mask` satırlarını yorum yap ve farkı izle.
3. Windows'ta "Animasyon efektleri"ni kapat: kartlar anında açılır, mercek kaymaz.
