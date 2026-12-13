import type { ReactNode } from "react";
import { AlertTriangle, Info, OctagonAlert } from "lucide-react";

/**
 * Tek uyarı bileşeni (F12.7): bilgi, uyarı ve hata bildirimleri aynı görünür. Hata
 * `role="alert"` (ekran okuyucu hemen okur), diğerleri `role="status"`. Renk tek başına
 * anlam taşımaz: her tonun simgesi var.
 */
export function Banner({
  tone = "info",
  children,
}: {
  tone?: "info" | "warning" | "error";
  children: ReactNode;
}) {
  const Icon =
    tone === "error" ? OctagonAlert : tone === "warning" ? AlertTriangle : Info;
  return (
    <div
      className="banner"
      data-tone={tone}
      role={tone === "error" ? "alert" : "status"}
    >
      <Icon size={15} aria-hidden />
      <span>{children}</span>
    </div>
  );
}
