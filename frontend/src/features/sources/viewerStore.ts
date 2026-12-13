import { create } from "zustand";

/**
 * Kaynak paneli (F12.1): bir atıfa tıklanınca uygulamadan çıkılmaz; sağdan bir panel açılır,
 * PDF doğru sayfada görünür, kullanılan parça üstte alıntı olarak durur.
 *
 * Panel bir cevabın bütün kaynaklarını birlikte tutar; `[1] [2] [3]` arasında panelden
 * geçilir. Doküman analizindeki "(s. N)" atıfı ise tek dokümanın bir sayfasıdır: alıntı yoktur.
 */
export interface ViewerSource {
  n: number;
  document_id: string;
  filename: string;
  page: number;
  /** Modele giden parça; analiz atıfında boş. */
  text: string;
  score?: number | null;
}

interface ViewerState {
  sources: ViewerSource[];
  index: number;
  open: (sources: ViewerSource[], index: number) => void;
  select: (index: number) => void;
  close: () => void;
}

export const useSourceViewer = create<ViewerState>((set) => ({
  sources: [],
  index: 0,
  open: (sources, index) => set({ sources, index }),
  select: (index) =>
    set((s) => ({
      index: Math.max(0, Math.min(index, s.sources.length - 1)),
    })),
  close: () => set({ sources: [], index: 0 }),
}));

/** Bağlantı tıklamasını panele çevirir; Ctrl/orta tık gibi değiştiriciler tarayıcıya kalır
 * (yeni sekmede açmak isteyen yine açabilir). */
export function viewerLinkHandler(sources: ViewerSource[], index: number) {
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
    useSourceViewer.getState().open(sources, index);
  };
}
