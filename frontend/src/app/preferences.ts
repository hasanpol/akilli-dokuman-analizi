import { create } from "zustand";
import { persist } from "zustand/middleware";

export type AnswerMode = "strict" | "analysis";
interface Preferences {
  rail: boolean;
  model: string;
  temperature: number;
  /** Cevap modu (F10.5): kaynağa sadık ya da kaynaklı cevap + değerlendirme. */
  mode: AnswerMode;
  setRail(value: boolean): void;
  setModel(value: string): void;
  setTemperature(value: number): void;
  setMode(value: AnswerMode): void;
}
export const usePreferences = create<Preferences>()(
  persist(
    (set) => ({
      rail: false,
      model: "ministral-3b",
      temperature: 0.3,
      mode: "strict",
      setRail: (rail) => set({ rail }),
      setModel: (model) => set({ model }),
      setTemperature: (temperature) => set({ temperature }),
      setMode: (mode) => set({ mode }),
    }),
    { name: "ada-kabuk" },
  ),
);
