/**
 * Yüklenebilen dosya biçimleri (F10). Sunucudaki liste esastır (GET /documents/formats);
 * buradaki `ACCEPT` yalnız dosya seçme penceresinin süzgecidir, sunucu yine denetler.
 */
import {
  FileImage,
  FileSpreadsheet,
  FileText,
  FileType2,
  Presentation,
  type LucideIcon,
} from "lucide-react";

export const ACCEPT = [
  ".pdf",
  ".docx",
  ".doc",
  ".odt",
  ".rtf",
  ".pptx",
  ".ppt",
  ".odp",
  ".xlsx",
  ".xlsm",
  ".xls",
  ".ods",
  ".csv",
  ".markdown",
  ".txt",
  ".md",
  ".html",
  ".htm",
  ".png",
  ".jpg",
  ".jpeg",
  ".tif",
  ".tiff",
  ".bmp",
  ".gif",
  ".webp",
].join(",");

/** Yükleme alanında gösterilen kısa liste. */
export const FORMAT_HINT =
  "PDF (taranmış dahil), Word, PowerPoint, Excel, CSV, metin, HTML ve görüntü";

const KIND: Record<string, { label: string; icon: LucideIcon }> = {
  pdf: { label: "PDF", icon: FileText },
  docx: { label: "Word", icon: FileType2 },
  pptx: { label: "Sunum", icon: Presentation },
  xlsx: { label: "Tablo", icon: FileSpreadsheet },
  csv: { label: "CSV", icon: FileSpreadsheet },
  text: { label: "Metin", icon: FileText },
  markdown: { label: "Markdown", icon: FileText },
  html: { label: "HTML", icon: FileText },
  image: { label: "Görüntü", icon: FileImage },
};

export function kindInfo(kind: string | undefined) {
  return KIND[kind ?? "pdf"] ?? { label: "Belge", icon: FileText };
}

/** "12 sayfa" / "8 slayt" ve varsa "· 3 sayfa OCR". */
export function sizeText(doc: {
  page_count: number;
  unit?: string;
  ocr_pages?: number;
}) {
  const unit = doc.unit ?? "sayfa";
  const ocr = doc.ocr_pages ? ` · ${doc.ocr_pages} ${unit} OCR` : "";
  return `${doc.page_count} ${unit}${ocr}`;
}
