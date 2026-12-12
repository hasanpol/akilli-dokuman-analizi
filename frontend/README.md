# frontend/

v2'nin arayüzü: React 19 + TypeScript + Vite + Tailwind CSS v4 + liquid-glass. Ayrıntılı tasarım: [PLAN §6](../docs/PLAN.md).

İlk kurulumda bu klasörde `npm ci` çalıştır. Geliştirmede proje kökünden ayrı pencerelerde `scripts\dev-backend.ps1` ve `scripts\dev-frontend.ps1` ile sunucuları başlat. Arayüz 5173, API 8000 portundadır. [Faz 5 anlatımında](../docs/walkthrough/faz5.md) örnek akış ve kontroller bulunur.

| Klasör | Ne var |
|---|---|
| `src/app/` | Uygulama kökü, yönlendirme, sağlayıcılar, genel stil |
| `src/components/liquid-glass/` | **Satıcı kodu**: shadcn ile kopyalandı, düzenlenmez |
| `src/components/ui/` | Cam sarmalayıcıları ve temel bileşenler (uygulama sadece bunları kullanır) |
| `src/components/layout/` | AppShell, Sidebar, Topbar |
| `src/features/<özellik>/` | Özellik başına: `components/`, `hooks/`, `api.ts`, `types.ts` |
| `src/hooks/`, `src/lib/` | Ortak hook'lar, API istemcisi, SSE, Türkçe metinler |
| `src/types/api.gen.ts` | Backend'in OpenAPI tanımından üretilir, elle yazılmaz |

Node.js yalnızca geliştirmede gerekir. Üretimde derlenmiş çıktıyı (`dist/`) backend sunar (PLAN K-05).
