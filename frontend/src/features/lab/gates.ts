/**
 * Kalite kapıları ve hız hedefleri (F12.6 ölçüm panosu). Değerler ölçüm raporlarından elle
 * aktarılır: Q1–Q12 `docs/RESULTS.md`, H1–H8 `eval/results/F11_hiz.md`. Ölçüm değişince bu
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
    value: "0,95",
    target: "≥ 0,95",
    state: "pass",
    source: "RESULTS",
  },
  {
    id: "Q2",
    title: "Recall@1",
    value: "0,70",
    target: "v1 ile aynı ortamda 0,70",
    state: "pass",
    source: "RESULTS · K-24",
  },
  {
    id: "Q3",
    title: "Üretim puanı 3B",
    value: "90/114",
    target: "91 (±2)",
    state: "pass",
    source: "RESULTS",
  },
  {
    id: "Q4",
    title: "Üretim puanı 8B",
    value: "98/114",
    target: "≥ 97",
    state: "pass",
    source: "RESULTS",
  },
  {
    id: "Q5",
    title: 'Yanlış "yok" (3B)',
    value: "4/57",
    target: "≤ 5",
    state: "pass",
    source: "RESULTS",
  },
  {
    id: "Q6",
    title: '"Yok" soruları',
    value: "6/6",
    target: "6/6",
    state: "pass",
    source: "RESULTS",
  },
  {
    id: "Q7",
    title: "Devam soruları (arama)",
    value: "9/10",
    target: "≥ 8/10",
    state: "pass",
    source: "RESULTS",
  },
  {
    id: "Q8",
    title: "Sıcak ilk token (3B)",
    value: "0,46 sn",
    target: "≤ 1 sn",
    state: "pass",
    source: "F11.4 kapısı",
  },
  {
    id: "Q9",
    title: "112 sayfa işleme",
    value: "3,9 sn",
    target: "≤ 25 sn",
    state: "pass",
    source: "F11.3",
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
    value: "%97",
    target: "≥ %80",
    state: "pass",
    source: "RESULTS",
  },
  {
    id: "Q12",
    title: "Arayüz kabulü",
    value: "otomatik ✔",
    target: "T1–T8, S1–S8",
    state: "info",
    source: "RESULTS · K-26",
  },
];

export const SPEED_GATES: Gate[] = [
  {
    id: "H1",
    title: "112 sayfa PDF işleme",
    value: "3,9 sn",
    target: "≤ 10 sn (önce 16,2)",
    state: "pass",
    source: "F11.3",
  },
  {
    id: "H2",
    title: 'Word → "Hazır"',
    value: "2,3 sn",
    target: "≤ 3 sn",
    state: "pass",
    source: "F11.2",
  },
  {
    id: "H3",
    title: "4 sayfa tarama (OCR)",
    value: "1,9 sn",
    target: "≤ 2 sn (önce 4,2)",
    state: "pass",
    source: "F11.3",
  },
  {
    id: "H4",
    title: "112 sayfa analiz",
    value: "122 sn",
    target: "≤ 150 sn (önce 298)",
    state: "pass",
    source: "F11.4",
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
    value: "0,69 sn",
    target: "≤ 2 sn (önce 9,1)",
    state: "pass",
    source: "F11.2",
  },
  {
    id: "H7",
    title: "Sıcak ilk token (3B)",
    value: "0,46 sn",
    target: "≤ 0,6 sn",
    state: "pass",
    source: "F11.4 kapısı",
  },
  {
    id: "H8",
    title: "Boşta kaldıktan sonra",
    value: "1,02 sn",
    target: "≤ 1 sn (önce 1,9)",
    state: "near",
    source: "F11.2",
  },
];
