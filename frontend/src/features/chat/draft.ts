import { create } from "zustand";
export const useChatDraft = create<{
  scope: string[];
  setScope: (ids: string[]) => void;
}>((set) => ({ scope: [], setScope: (scope) => set({ scope }) }));
