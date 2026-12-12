import { expect, it } from "vitest";
import { groupFor } from "./group";
it("UTC zamanını yerel takvimde gece yarısı ve yıl sınırına göre gruplar", () => {
  const now = new Date(2026, 0, 2, 0, 1);
  expect(
    [2, 1, -4, -5].map((d) =>
      groupFor(new Date(2026, 0, d, 23, 59).toISOString(), now),
    ),
  ).toEqual(["Bugün", "Dün", "Son 7 gün", "Daha eski"]);
});
