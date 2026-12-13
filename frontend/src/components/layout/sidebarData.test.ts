import { expect, it } from "vitest";
import { jobsActive, shortName, type Job } from "./sidebarData";

const job = (status: string) => ({ status }) as unknown as Job;

it("süren ya da sıradaki iş varken iş listesi sık yoklanır (F11.3)", () => {
  expect(jobsActive(undefined)).toBe(false);
  expect(jobsActive([job("done"), job("failed")])).toBe(false);
  expect(jobsActive([job("done"), job("running")])).toBe(true);
  expect(jobsActive([job("queued")])).toBe(true);
});

it("model adı açıklamasız gösterilir", () => {
  expect(shortName("Ministral 3B · hızlı")).toBe("Ministral 3B");
});
