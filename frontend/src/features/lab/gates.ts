/**
 * Kalite kapıları ve hız hedefleri (F12.6 ölçüm panosu). Değerler ölçüm raporlarından elle
 * aktarılır: Q1–Q12 `docs/RESULTS.md`, H1–H8 `eval/results/F11_hiz.md`,
 * Faz 14 ve 18 değerleri `eval/results/F14_sonuc.md` ve `F18_sonuc.md`, 25 Aralık'ta yinelenen
 * ölçümler `docs/tez/TEZ_FAZLARI.md`. Ölçüm değişince bu
 * liste de güncellenir (panoda gösterilen her sayının kaynağı bir rapordur).
 */
export interface Gate {
  id: string;
  title: string;
  /** Ölçülen değer (kısa). */
  value: string;
  /** Kapı ya da hedef. */
  target: string;
  state: "pass" | "near" | "info";
  source: string;
}

export const QUALITY_GATES: Gate[] = [
  {
    id: "Q1",
    title: "Recall@4 (57 soru)",
    value: "0,98",
    target: "≥ 0,95",
    state: "pass",
    source: "F14.5",
  },
  {
    id: "Q2",
    title: "Recall@1",
    value: "0,95",
    target: "≥ 0,80 (başlangıç: 0,70)",
    state: "pass",
    source: "F14.5",
  },
  {
    id: "Q3",
    title: "Üretim puanı 3B",
    value: "101/114",
    target: "≥ 90",
    state: "pass",
    source: "F14.5 · K-47",
  },
  {
    id: "Q4",
    title: "Üretim puanı 8B",
    value: "111/114",
    target: "≥ 98",
    state: "pass",
    source: "F14.5 · K-47",
  },
  {
    id: "Q5",
    title: 'Yanlış "yok" (8B / 3B)',
    value: "0 / 1",
    target: "≤ 5 / 57",
    state: "pass",
    source: "F14.5",
  },
  {
    id: "Q6",
    title: '"Yok" soruları',
    value: "6/6",
    target: "6/6",
    state: "pass",
    source: "F14.5",
  },
  {
    id: "Q7",
    title: "Devam soruları (arama)",
    value: "10/10",
    target: "≥ 8/10",
    state: "pass",
    source: "F14.5",
  },
  {
    id: "Q8",
    title: "Sıcak ilk token (3B)",
    value: "1,1 sn",
    target: "≤ 1 sn (önce 0,5; arama artık yeniden sıralıyor)",
    state: "near",
    source: "F14.7",
  },
  {
    id: "Q9",
    title: "112 sayfa işleme",
    value: "6–10 sn",
    target: "≤ 25 sn",
    state: "pass",
    source: "TEZ_FAZLARI",
  },
  {
    id: "Q10",
    title: "BİLGE 9B durma",
    value: "63/63",
    target: "kontrolsüz üretim yok",
    state: "pass",
    source: "RESULTS",
  },
  {
    id: "Q11",
    title: "Çekirdek test kapsamı",
    value: "%94",
    target: "≥ %80",
    state: "pass",
    source: "TEZ_FAZLARI",
  },
  {
    id: "Q12",
    title: "Arayüz kabulü",
    value: "otomatik ✔",
    target: "T1–T8, S1–S8",
    state: "info",
    source: "RESULTS · K-26",
  },
  {
    id: "Q13",
    title: "ÇÜ mevzuat testi (saklı 33 soru)",
    value: "69/100",
    target: "başlangıç 35/100",
    state: "info",
    source: "F14_sonuc",
  },
];

export const SPEED_GATES: Gate[] = [
  {
    id: "H1",
    title: "112 sayfa PDF işleme",
    value: "6–10 sn",
    target: "≤ 10 sn (önce 16,2)",
    state: "near",
    source: "TEZ_FAZLARI",
  },
  {
    id: "H2",
    title: 'Word → "Hazır"',
    value: "7,9 sn",
    target: "≤ 3 sn (önce 2,3; embedding CPU’da)",
    state: "info",
    source: "F14.7",
  },
  {
    id: "H3",
    title: "4 sayfa tarama (OCR)",
    value: "1,6 sn",
    target: "≤ 2 sn (önce 4,2)",
    state: "pass",
    source: "F14.7",
  },
  {
    id: "H4",
    title: "112 sayfa analiz",
    value: "122 sn",
    target: "≤ 150 sn (önce 298)",
    state: "pass",
    source: "F14.7",
  },
  {
    id: "H5",
    title: "Kısa doküman analizi",
    value: "~58 sn",
    target: "yüklemeden sonra kendiliğinden hazır",
    state: "pass",
    source: "F11.5",
  },
  {
    id: "H6",
    title: "Açılıştan sonra ilk soru",
    value: "9,4 sn",
    target: "≤ 2 sn (önce 0,7 sn, 3B ile; varsayılan artık 8B)",
    state: "info",
    source: "F14.7",
  },
  {
    id: "H7",
    title: "Sıcak ilk token (3B)",
    value: "1,1 sn",
    target: "≤ 0,6 sn (önce 0,46)",
    state: "info",
    source: "F14.7",
  },
  {
    id: "H8",
    title: "Boşta kaldıktan sonra",
    value: "9,9 sn",
    target: "≤ 1 sn (önce 1,0 sn, 3B ile; varsayılan artık 8B)",
    state: "info",
    source: "F14.7",
  },
  {
    id: "H9",
    title: "Mevzuat sorusu, cevabın tamamı (8B)",
    value: "12,6 sn",
    target: "≤ 15 sn (önce 27,7)",
    state: "pass",
    source: "F18_sonuc",
  },
];
