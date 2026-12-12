import { fetchApi } from "./api";

/*
 * PDF'i doğrudan adres (/api/documents/<id>/file) olarak açmak yerine JavaScript ile indirip
 * tarayıcının kendi belleğindeki bir "blob:" adresinden gösterir.
 *
 * Neden: Internet Download Manager gibi indirme yöneticilerinin tarayıcı eklentileri,
 * PDF türündeki her sayfa yüklemesini yakalayıp "indirme" olarak kendisine almaya çalışır.
 * O zaman önizleme çerçevesi beyaz kalır, yeni sekme boş açılır. fetch ile alınan veriden
 * üretilen blob: adresini ise bu eklentiler yakalamaz; Chrome'un PDF görüntüleyicisi
 * "#page=N" ile doğru sayfayı açar.
 *
 * Aynı doküman için PDF bir kez indirilir (oturum boyunca saklanır). Doküman kimliği
 * içeriğin parmak izi olduğu için saklanan dosya eskimez.
 */
const cache = new Map<string, Promise<string>>();

export function pdfObjectUrl(documentId: string): Promise<string> {
  let url = cache.get(documentId);
  if (!url) {
    url = fetchApi("/documents/" + encodeURIComponent(documentId) + "/file")
      .then((response) => response.blob())
      .then((blob) =>
        URL.createObjectURL(new Blob([blob], { type: "application/pdf" })),
      );
    url.catch(() => cache.delete(documentId)); // hata kalıcı olmasın, tekrar denenebilsin
    cache.set(documentId, url);
  }
  return url;
}

/** PDF'i yeni sekmede, verilen sayfada açar. Tıklama anında çağrılmalıdır. */
export function openPdf(
  documentId: string,
  page: number,
  onError: (error: Error) => void,
): void {
  // Sekme tıklama anında boş açılır; veri gelince adresi verilir. Önce veriyi bekleyip
  // sonra açmaya çalışmak, tarayıcının açılır pencere engelleyicisine takılır.
  const tab = window.open("", "_blank");
  pdfObjectUrl(documentId)
    .then((url) => {
      const target = url + "#page=" + page;
      if (tab) tab.location.href = target;
      else window.location.href = target;
    })
    .catch((error: Error) => {
      tab?.close();
      onError(error);
    });
}

/** Bağlantı tıklamasını PDF açmaya çevirir; Ctrl/orta tık gibi değiştiriciler tarayıcıya kalır. */
export function pdfLinkHandler(
  documentId: string,
  page: number,
  onError: (error: Error) => void,
) {
  return (event: {
    preventDefault: () => void;
    button: number;
    ctrlKey: boolean;
    metaKey: boolean;
    shiftKey: boolean;
  }) => {
    if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey)
      return;
    event.preventDefault();
    openPdf(documentId, page, onError);
  };
}
