import { create } from "zustand";

/**
 * Sohbetin yazı kutusundan yüklenen dosyalar, işlenmeleri bitince o sohbetin kapsamına
 * kendiliğinden eklenir ("bu dosyayı sormak için ekledim"). Kenar kütüphanesinden yüklenen
 * dosyalar buraya girmez: kütüphaneye eklemek, sohbete seçmek demek değildir.
 *
 * Kayıt, yükleme işinin kimliğini ve hedef sohbeti tutar (henüz oluşmamış sohbet için
 * "draft"). İş bitmeden kullanıcı soru gönderip sohbet oluşursa hedef yeni sohbete taşınır.
 */
export const DRAFT = "draft";

interface Pending {
  job: string;
  target: string;
}

export const useAutoScope = create<{
  pending: Pending[];
  add: (jobs: string[], target: string) => void;
  remove: (jobs: string[]) => void;
  retarget: (from: string, to: string) => void;
}>((set) => ({
  pending: [],
  add: (jobs, target) =>
    set((s) => ({
      pending: [...s.pending, ...jobs.map((job) => ({ job, target }))],
    })),
  remove: (jobs) =>
    set((s) => ({ pending: s.pending.filter((p) => !jobs.includes(p.job)) })),
  retarget: (from, to) =>
    set((s) => ({
      pending: s.pending.map((p) =>
        p.target === from ? { ...p, target: to } : p,
      ),
    })),
}));
