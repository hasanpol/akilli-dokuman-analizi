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
