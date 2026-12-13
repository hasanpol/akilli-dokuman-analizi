/**
 * Model cevabını Markdown olarak çizmeden önce düzeltir.
 *
 * Yerel modeller (özellikle uzun raporlarda) cevabı bazen bütünüyle bir ```markdown
 * kod çitine sarar ya da her satırı aynı miktarda girintiler. Markdown bunları "kod
 * bloğu" sayar: cevap düz yazı yerine tek renkli, kaydırmalı bir terminal kutusunda
 * görünür. Burada yalnız bu sarmalayıcı kaldırılır; cevabın içindeki gerçek kod
 * blokları (```python …) olduğu gibi kalır. Akış sırasında kapanış çiti henüz
 * gelmemiş olabilir; o durumda da açılış çiti kaldırılır.
 */
const MARKDOWN_FENCE = /^[ \t]*(`{3,}|~{3,})[ \t]*(markdown|md)[ \t]*$/i;
const BARE_FENCE = /^[ \t]*(`{3,}|~{3,})[ \t]*$/;
const ANY_FENCE = /^[ \t]*(`{3,}|~{3,})/;
const MARKDOWN_START = /^[ \t]*(#{1,6}\s|[-*+]\s|\d+[.)]\s|\*\*|>|\|)/;

export function unwrapAnswer(text: string): string {
  const lines = text.replace(/\r\n?/g, "\n").split("\n");
  const first = lines.findIndex((l) => l.trim() !== "");
  if (first < 0) return text;

  // Çitin sarmalayıcı olup olmadığı: dili markdown/md ise her zaman; dilsizse yalnız
  // cevabın ilk satırıysa ve ardından Markdown biçimli bir satır geliyorsa.
  const isWrapper = (i: number) => {
    if (MARKDOWN_FENCE.test(lines[i])) return true;
    if (i !== first || !BARE_FENCE.test(lines[i])) return false;
    const next = lines.slice(i + 1).find((l) => l.trim() !== "");
    return next !== undefined && MARKDOWN_START.test(next);
  };

  const kept: string[] = [];
  let wrapper: string | null = null; // açık sarmalayıcının çit karakterleri
  let inner = false; // sarmalayıcının içindeki gerçek bir kod bloğu açık mı
  let outsideCode: string | null = null; // sarmalayıcı dışındaki açık kod bloğu
  lines.forEach((line, i) => {
    const fence = ANY_FENCE.exec(line)?.[1];
    if (wrapper !== null) {
      if (fence && fence[0] === wrapper[0] && fence.length >= wrapper.length) {
        if (inner) inner = BARE_FENCE.test(line) ? false : true;
        else if (BARE_FENCE.test(line)) {
          wrapper = null; // sarmalayıcı kapandı: çit satırı atılır
          return;
        } else inner = true;
      }
      kept.push(line);
      return;
    }
    if (outsideCode !== null) {
      if (fence && fence[0] === outsideCode[0] && BARE_FENCE.test(line))
        outsideCode = null;
      kept.push(line);
      return;
    }
    if (fence && isWrapper(i)) {
      wrapper = fence;
      return; // açılış çiti atılır
    }
    if (fence) outsideCode = fence;
    kept.push(line);
  });
  return dedent(kept).join("\n").trim();
}

/** Bütün dolu satırlarda ortak olan baştaki boşluğu siler (4+ boşluk = kod bloğu sayılır). */
function dedent(lines: string[]): string[] {
  const indents = lines
    .filter((l) => l.trim() !== "")
    .map((l) => /^[ \t]*/.exec(l)![0].replace(/\t/g, "    ").length);
  const common = indents.length ? Math.min(...indents) : 0;
  if (!common) return lines;
  return lines.map((l) => {
    let removed = 0,
      i = 0;
    while (
      i < l.length &&
      removed < common &&
      (l[i] === " " || l[i] === "\t")
    ) {
      removed += l[i] === "\t" ? 4 : 1;
      i++;
    }
    return l.slice(i);
  });
}
