export const groups = ["Bugün", "Dün", "Son 7 gün", "Daha eski"] as const;
function day(date: Date) {
  // Yerel takvim günü; yaz saati nedeniyle bir gün 23 veya 25 saat sürebilir.
  return (
    Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()) / 86400000
  );
}
export function groupFor(timestamp: string, today = new Date()) {
  const age = day(today) - day(new Date(timestamp));
  return groups[age <= 0 ? 0 : age === 1 ? 1 : age < 7 ? 2 : 3];
}
