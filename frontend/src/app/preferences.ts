import { create } from "zustand";
import { persist } from "zustand/middleware";

interface Preferences {
  rail: boolean;
  model: string;
  temperature: number;
  setRail(value: boolean): void;
  setModel(value: string): void;
  setTemperature(value: number): void;
}
export const usePreferences = create<Preferences>()(
  persist(
    (set) => ({
      rail: false,
      model: "ministral-3b",
      temperature: 0.3,
      setRail: (rail) => set({ rail }),
      setModel: (model) => set({ model }),
      setTemperature: (temperature) => set({ temperature }),
    }),
    { name: "ada-kabuk" },
  ),
);
