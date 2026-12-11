# Spike: liquid-glass (F0.7, 12 Aralık 2026)

**Soru:** Kütüphane nasıl kurulur, hangi sürümlere kilitlenmeli, hangi bileşen arayüzde nereye oturur, hangi tuzaklar var?
**Kaynaklar:** kayıt defteri JSON'ları (`/r/liquid-glass.json`, `/r/registry.json`, `/r/button.json`), GitHub `bilalgursen/liquid-glass` (README, package.json, LICENSE), belge sayfaları (installation, introduction ve 16 bileşen sayfası).

## Kurulum ve sürüm sabitleri (F5.2 bunları kullanır)
| | Değer |
|---|---|
| Kurulum komutu | `npx shadcn@4.24.1 add https://liquidglass.onemorethink.dev/r/liquid-glass.json` (sürüm README'den; belge sayfasında gizli) |
| Ne kopyalanır | 39 dosya → `components/liquid-glass/` (`engine.ts`, `glass-*.tsx`, `controls/…`, `dom-snapshot.ts`) |
| npm bağımlılıkları | **yalnızca** `@ui-sdk/core@0.1.0-beta.13` ve `@ui-sdk/react@0.1.0-beta.13` (tam sürüm, `^` yok). Başka devDependency, registryDependency, cssVars yok |
| Gereksinim | React ^19.2, Tailwind CSS ^4.3 (`@tailwindcss/vite`), `@/` takma adı. CSS dosyası içe aktarılmaz; bileşenler kendi kurallarını ekler |
| Lisans | MIT. `engine.ts` ve `dom-snapshot.ts` içindeki MIT atıf başlıkları **aynen korunur** |
| Sürüm | Site "v3.4 Beta" diyor (bileşen günlükleri v3.4.8'e kadar, 11 Aralık). GitHub'da yayımlanmış sürüm etiketi yok; kopyalanan kodun hangi commit'ten geldiği F5.2'de `components/liquid-glass/VERSION.md`'ye yazılır |

**Tutarsızlık:** Kurulum sayfası "No dependencies" diyor ama komut UI SDK kuruyor. Bileşen sayfaları ve JSON doğruyu söylüyor (UI SDK gerekli).

## Önemli teknik notlar
1. **İçe aktarma:** `index.ts` yalnızca bir kısım bileşeni dışa aktarıyor (Button, Tabs, Layer vb.). Dialog, Toast, Select, Menu, Popover, Search, Input, Accordion ve kontroller (`controls/RangeSlider`, `Switch`, `Checkbox`) kendi dosyalarından içe aktarılır. Bu karmaşayı `components/ui/` sarmalayıcıları gizler (PLAN G3).
2. **Kök gereksinimi:** Yalnızca `GlassToaster` bir kez köke konur. Başka sağlayıcı (provider) yok.
3. **WebGL2 bağlamları:** Cam yüzeylerin hepsi **tek paylaşılan** bağlamla çizilir (`runtime.ts`). Slider, Switch ve Checkbox ayrı bir çizici kullanır; `useGlassCanvas` her kontrol için ayrı canvas açtığından kontrol başına bağlam olması muhtemel. Sweep ayrıca bir bağlam açabilir. **F5.2'de tarayıcıda sayılacak.** O zamana kadar PLAN G2 kuralı (listelerde bu kontroller yok, sayfa başına ≤ 4) geçerli.
4. **WebGL2 yoksa** her bileşen düz "buzlu" CSS görünümüne düşer, hiçbir zaman boş kutu kalmaz.
5. **Hareket azaltma:** Bütün bileşenler `prefers-reduced-motion`'a uyar (yaylar durur, açılışlar anlık olur).
6. **Erişilebilirlik altyapısı** UI SDK'den geliyor: Dialog'da odak tuzağı, Escape ve sayfanın etkisizleşmesi (inert); Select/Search combobox; Switch/Checkbox doğru `role`. Dialog, Popover ve Toast tarayıcının üst katmanını (top layer) kullanır, z-index ayarı gerekmez.
7. **Performans:** Çizim döngüsü yalnızca bir yay hareket ederken çalışır, durunca tamamen durur. `GlassCard live` her karede yeniden çizer; **kullanılmaz**. Belgeler aynı ekranda çok sayıda Badge, Select, Toast ya da ActionButton kullanmamayı öneriyor.
8. **Varsayılan metinler İngilizce:** `clearLabel='Clear'`, Toaster `labels={less:'Show less', clear:'Clear'}`, `aria-label='Notifications'`, Search `empty='No results'`, Accordion `'Previous'/'Next'/'Close'`, kontrollerde `label='Volume'` vb. **Sarmalayıcılar bunları Türkçe değerlerle verir** (`lib/strings.ts`).
9. **Varsayılan renk** `color='#3291FF'` (mavi) → marka yeşili `#01692C` ile ezilir.

## Bileşen → arayüzdeki yeri
| Arayüz öğesi (PLAN §6) | Bileşen | Karar / not |
|---|---|---|
| Topbar gezinmesi (Sohbet · Dokümanlar · Laboratuvar) | `GlassTabs` (`options`, `value`, `onValueChange`, `aria-label` zorunlu, `size='md'`) | Doğrudan uygun. Segmentli kontrol, klavye desteği hazır |
| Sidebar paneli, Topbar kapsülü, Composer zemini | `GlassCard` (`material`, `tint`, `blur`; `live` kapalı) | Yüzen krom yüzeyleri |
| "Yeni sohbet" | `GlassButton material="tinted"` + marka rengi sınıfı | Birincil eylem |
| Composer giriş alanı | `GlassCard` içinde kendi `<textarea>`'mız | `GlassInput` tek satırlık (native `input`); çok satırlı mesaj için uygun değil |
| Sohbet arama (sidebar) | `GlassInput` (`start` ikonu, `clearable`, Türkçe `clearLabel`) | `GlassSearch` katmanlı arama içindir, bizim için fazla karmaşık |
| Model seçici (3 model) | `GlassSelect` (`options`, `value`, `onValueChange`, `label`) | Durum noktası ve "Bilge ile geliştirilmiştir" notu seçeneğin etiketinde |
| Sıcaklık | `RangeSlider` (`min 0`, `max 1`, `step 0.1`, `label='Yaratıcılık'`, `color='#01692C'`) | Tekil kontrol, WebGL bütçesine sayılır |
| Sohbet satırı ⋯ menüsü | `GlassDropdownMenu` (Item: `onSelect`, `destructive`) | Yeniden adlandır / indir / sil |
| Silme onayı | `GlassDialog` ya da `createConfirm` (`Close variant='destructive'`) | Odak tuzağı ve Escape hazır |
| Bildirimler | `GlassToaster` (kökte bir kez, `side='bottom'`, `align='end'`) + `toast.success/error/loading/promise` | Yükleme ilerlemesi için `toast.promise`/`update` |
| Atıf `[1]` alıntısı | **Kendi hafif tooltip'imiz** (CSS) | `GlassPopover` açıkken tetikleyiciyi gizliyor; metin içi rozette uygun değil |
| "Kullanılan parçalar" | **Düz CSS açılır panel** | Mesaj listesinde cam yok (PLAN G1); `GlassAccordion` cam paneldir |
| Model durumu, doküman durumu rozetleri | **Düz CSS rozet** | `GlassBadge` kayan yazılı (marquee) ve dikkat çekici; birden fazlası birbiriyle yarışır |
| Kütüphane kapsam kutucukları | **Düz CSS checkbox** | `Checkbox` WebGL kontrolü; listede kullanılmaz (G2) |
| Laboratuvar: "Yeniden indeksle" | `GlassActionButton` (`onAction` Promise döner, `pendingLabel`, `successLabel`) | Ekran başına bir tane |

## Kararlar
- Sürümler yukarıdaki tabloda sabit; `package.json`'da `^` olmadan yazılır.
- PLAN G2 güncellendi: paylaşılan motor bağlamı + kontrol bağlamları; sayı F5.2'de ölçülecek.
- Kurulumda `components.json` takma adlarının (`@/components` → `src/components`) dosyaları `src/components/liquid-glass/` altına koyduğu F5.2'de doğrulanır; koymazsa elle kopyalama yolu (belgelerde var) kullanılır.

## Doğrulanamayanlar (F5.2'ye devredildi)
`engine.ts`'in ilk satırları (dış import var mı), kontrol başına WebGL bağlam sayısı, GitHub'daki kesin commit, shadcn CLI'ın `src/` yol eşlemesi.
