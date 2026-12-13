import { expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { Highlight } from "./DocumentDetail";
it("regex karakterleri metin olarak aranır, HTML kaçırılır", () => {
  const result = renderToStaticMarkup(
    <Highlight text={"[1] <script> [1]"} query="[1]" />,
  );
  expect(result.match(/<mark>/g)).toHaveLength(2);
  expect(result).toContain("&lt;script&gt;");
});

it("önden analiz sırada ya da sürerken durum yenilenir", async () => {
  const { prefetching } = await import("./DocumentDetail");
  expect(prefetching("queued")).toBe(true);
  expect(prefetching("running")).toBe(true);
  expect(prefetching("ready")).toBe(false);
  expect(prefetching(undefined)).toBe(false);
});
