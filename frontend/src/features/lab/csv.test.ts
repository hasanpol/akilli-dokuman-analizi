import { expect, it } from "vitest";
import { parseCsv } from "./csv";
it("tırnak içindeki ayraç, satır sonu ve çift tırnak korunur", () => {
  expect(parseCsv('ad;not\r\n"deney;1";"iki\nsatır ""alıntı"""\r\n')).toEqual([
    ["ad", "not"],
    ["deney;1", 'iki\nsatır "alıntı"'],
  ]);
});
