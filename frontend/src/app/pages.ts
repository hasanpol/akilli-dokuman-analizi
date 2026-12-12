export const pages = [
  { value: "/chat", label: "Sohbet" },
  { value: "/documents", label: "Dokümanlar" },
  { value: "/lab", label: "Laboratuvar" },
] as const;
export type Page = (typeof pages)[number];
