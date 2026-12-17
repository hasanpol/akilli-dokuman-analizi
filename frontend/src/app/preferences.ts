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
/** Ölçülen kurulum (F14): 8B, sıcaklık 0, kaynağa sadık kip. */
export const ANSWER_DEFAULTS = {
  model: "ministral-8b",
  temperature: 0,
  mode: "strict" as AnswerMode,
};

/**
 * Tarayıcıda saklı eski tercihler bir kez ölçülen kuruluma çekilir. F14'e kadar varsayılan 3B ve
 * sıcaklık 0,3'tü: kullanıcı, ölçümü yapılandan farklı bir sistemle konuşuyordu.
 */
export function migratePreferences(stored: unknown): Preferences {
  return { ...(stored as Preferences), ...ANSWER_DEFAULTS };
}

export const usePreferences = create<Preferences>()(
  persist(
    (set) => ({
      rail: false,
      ...ANSWER_DEFAULTS,
      setRail: (rail) => set({ rail }),
      setModel: (model) => set({ model }),
      setTemperature: (temperature) => set({ temperature }),
      setMode: (mode) => set({ mode }),
    }),
    { name: "ada-kabuk", version: 1, migrate: migratePreferences },
  ),
);
