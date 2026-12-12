import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { pages } from "./pages";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
const client = new QueryClient({
  defaultOptions: { queries: { retry: 1, staleTime: 5000 } },
});

const Showcase = import.meta.env.DEV
  ? lazy(() => import("./GlassShowcase"))
  : null;

export function App() {
  return (
    <QueryClientProvider client={client}>
      <Routes>
        {pages.map((page) => (
          <Route
            key={page.value}
            path={page.value + (page.value === "/lab" ? "" : "/:id?")}
            element={<AppShell page={page} />}
          />
        ))}
        {Showcase && (
          <Route
            path="/dev/glass"
            element={
              <Suspense>
                <Showcase />
              </Suspense>
            }
          />
        )}
        <Route path="*" element={<Navigate to="/chat" replace />} />
      </Routes>
    </QueryClientProvider>
  );
}
