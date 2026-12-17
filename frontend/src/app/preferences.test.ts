import { expect, it } from "vitest";
import { ANSWER_DEFAULTS, migratePreferences } from "./preferences";

it("eski tercihler ölçülen kuruluma çekilir, kenar menüsü tercihi korunur", () => {
  const old = {
    rail: true,
    model: "ministral-3b",
    temperature: 0.3,
    mode: "analysis",
  };
  expect(migratePreferences(old)).toMatchObject({
    rail: true,
    ...ANSWER_DEFAULTS,
  });
  expect(ANSWER_DEFAULTS).toEqual({
    model: "ministral-8b",
    temperature: 0,
    mode: "strict",
  });
});
