import { readFileSync, readdirSync, statSync } from "node:fs";
import { gzipSync } from "node:zlib";
import { resolve } from "node:path";

// Gzip boyutları aktarım maliyetini, görsel sınırı yerel dosya boyutunu ölçer.
const root = resolve(import.meta.dirname, "../dist");
const manifest = JSON.parse(readFileSync(resolve(root, ".vite/manifest.json"), "utf8"));
const entry = Object.keys(manifest).find((key) => manifest[key].isEntry);
const initial = new Set();
function visit(key) {
  const chunk = manifest[key];
  if (initial.has(chunk.file)) return;
  initial.add(chunk.file);
  for (const imported of chunk.imports ?? []) visit(imported);
}
visit(entry);
const gzip = (name) => gzipSync(readFileSync(resolve(root, name))).length;
const initialBytes = [...initial].reduce((sum, file) => sum + gzip(file), 0);
const assets = readdirSync(resolve(root, "assets"));
const totalBytes = assets.filter((file) => file.endsWith(".js")).reduce((sum, file) => sum + gzip("assets/" + file), 0);
const imageBytes = Math.max(0, ...assets.filter((file) => /\.(webp|png|jpg)$/.test(file)).map((file) => statSync(resolve(root, "assets", file)).size));
const checks = [["İlk JS (gzip)", initialBytes, 300_000], ["Tüm JS (gzip)", totalBytes, 400_000], ["En büyük görsel", imageBytes, 250_000]];
for (const [name, bytes, limit] of checks) {
  console.log(`${name}: ${bytes} / ${limit} bayt`);
  if (bytes > limit) process.exitCode = 1;
}
