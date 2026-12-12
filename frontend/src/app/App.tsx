import { lazy, Suspense } from "react";

const Showcase = import.meta.env.DEV ? lazy(() => import("./GlassShowcase")) : null;

export function App() {
  if (Showcase && typeof location !== "undefined" && location.pathname === "/dev/glass") {
    return <Suspense><Showcase /></Suspense>;
  }
  return <main><h1>Akıllı Doküman Analizi</h1></main>;
}
