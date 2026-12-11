# frontend/

v2'nin arayüzü: React 19 + TypeScript + Vite + Tailwind CSS v4 + liquid-glass. Ayrıntılı tasarım: [PLAN §6](../docs/PLAN.md).

F5.1'de Vite iskeleti buraya kurulacak. Hedef yapı:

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
