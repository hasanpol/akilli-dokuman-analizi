"""Mevzuat testinin puanlanması (F13.5): soru ayrımı, kaynak denetimi ve puan özeti.

Puanı betik vermez: cevap, referansla karşılaştırılarak elle puanlanır ve
results/mevzuat/puan_<etiket>.json dosyasına yazılır (git dışı). Biçimi:
  {"P01": {"puan": 60, "hata": "eksik", "gerekce": "..."}}

  split   Soruların yaklaşık %30'unu "saklı" ayırır (datasets/mevzuat/sakli.csv). Saklı sorular
          iyileştirme sırasında okunmaz; ilk ve son koşunun puanı yalnız en sonda verilir.
  show    Puanlanacak cevapları referanslarıyla yan yana yazar. Saklı sorular ancak --sakli ile.
  report  Puanları gruba ve hata türüne göre özetler (results/mevzuat/ozet_<etiket>.md).

Kullanım (proje kökünde):
  backend\\.venv\\Scripts\\python -m eval.runners.puan show --label mevzuat_temel --group P
  backend\\.venv\\Scripts\\python -m eval.runners.puan report --label mevzuat_temel
"""

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from statistics import mean
from typing import Any

from eval.common import read_csv, write_csv
from eval.runners.mevzuat import MEVZUAT_DIR
from eval.runners.referans import load_references, squeeze
from eval.runners.senaryo import EXCEL_DIR, load_scenarios, read_records, run_path

SPLIT_FILE = MEVZUAT_DIR / "sakli.csv"
SPLIT_SEED = 13
HELD_OUT_RATIO = 0.3
# Ayrımdan önce cevabı okunmuş sorular (F13.3 denemesi); saklı olamazlar.
ALREADY_SEEN = frozenset({"P01", "P02", "P03", "Ö07", "MT01", "R09", "A05", "A09"})

# Puan → sonuç eşikleri (hocanın tablosundaki seçeneklerin adıyla)
PASS, PARTIAL = 80, 40
ERRORS = {
    "yanlis_yok": "Cevap belgede var, 'yok' dedi",
    "yanlis_bilgi": "Yanlış bilgi verdi",
    "eski_belge": "Yürürlükten kalkmış belgeyi kullandı",
    "baska_konu": "Başka konunun hükmünü cevap diye verdi",
    "eksik": "Doğru ama zorunlu bilgi eksik",
    "sormadi": "Eksik bilgiyi sormadı, kesin konuştu",
    "davranis": "Beklenen davranışı göstermedi",
}


def result_name(score: int) -> str:
    if score >= PASS:
        return "Başarılı"
    return "Kısmen başarılı" if score >= PARTIAL else "Başarısız"


def group_of(test_id: str) -> str:
    """P01 → P, MT03 → MT."""
    return test_id.rstrip("0123456789")


def choose_held_out(ids: Iterable[str], seen: Iterable[str] = ALREADY_SEEN) -> list[str]:
    """Her gruptan aynı oranda, sabit tohumla seçer; aynı liste her zaman aynı sonucu verir."""
    groups: dict[str, list[str]] = defaultdict(list)
    for test_id in ids:
        groups[group_of(test_id)].append(test_id)
    generator = random.Random(SPLIT_SEED)
    chosen: list[str] = []
    for group in sorted(groups):
        members = sorted(groups[group])
        candidates = [m for m in members if m not in set(seen)]
        chosen += generator.sample(candidates, round(len(members) * HELD_OUT_RATIO))
    return sorted(chosen)


def held_out() -> set[str]:
    return {row["test_id"] for row in read_csv(SPLIT_FILE)}


def evidence_given(reference: Mapping[str, Any], turns: Sequence[Mapping[str, Any]]) -> str:
    """Referansın dayandığı metin modele verildi mi?

    "tam": bütün alıntılar verilen parçalarda, "kismi": bazıları, "sayfa": yalnız aynı sayfadan
    başka parça, "yok": hiçbiri, "-": referansın kaynağı yok (davranış sorusu).
    """
    quotes = reference["kaynaklar"]
    if not quotes:
        return "-"
    given = [s for turn in turns for s in turn["sources"]]
    texts = [squeeze(s["text"]) for s in given]
    pages = {(Path(s["filename"]).stem, s["page"]) for s in given}
    found = [any(squeeze(q["alinti"]) in text for text in texts) for q in quotes]
    if all(found):
        return "tam"
    if any(found):
        return "kismi"
    return "sayfa" if any((q["dosya"], q["sayfa"]) in pages for q in quotes) else "yok"


def split(_: argparse.Namespace) -> int:
    if SPLIT_FILE.exists():
        raise SystemExit(f"{SPLIT_FILE.name} zaten var; ayrım sonradan değiştirilmez.")
    ids = choose_held_out(s.id for s in load_scenarios())
    write_csv(SPLIT_FILE, ["test_id"], [[test_id] for test_id in ids])
    print(f"{len(ids)} soru saklandı → {SPLIT_FILE}")
    return 0


def show(args: argparse.Namespace) -> int:
    references = {r["id"]: r for r in load_references()}
    hidden = set() if args.sakli else held_out()
    for test_id, record in read_records(run_path(args.label)).items():
        if test_id in hidden or (args.group and group_of(test_id) != args.group):
            continue
        reference = references[test_id]
        print(f"\n## {test_id}  kaynak: {evidence_given(reference, record['turns'])}")
        for turn in record["turns"]:
            print(f"SORU: {turn['question']}\nCEVAP: {turn['answer']}")
            print(
                "PARÇA:",
                "; ".join(f"{s['filename'][:45]} s.{s['page']}" for s in turn["sources"]),
            )
        print(f"REFERANS: {reference['cevap']}\nZORUNLU: {reference['zorunlu']}")
    return 0


def summary_lines(
    label: str,
    scores: Mapping[str, Mapping[str, Any]],
    evidence: Mapping[str, str],
) -> list[str]:
    def row(name: str, ids: Sequence[str]) -> str:
        values = [int(scores[i]["puan"]) for i in ids]
        results = Counter(map(result_name, values))
        cells = [results[n] for n in ("Başarılı", "Kısmen başarılı", "Başarısız")]
        return f"| {name} | {len(ids)} | {mean(values):.1f} | " + " | ".join(map(str, cells)) + " |"

    groups: dict[str, list[str]] = defaultdict(list)
    for test_id in scores:
        groups[group_of(test_id)].append(test_id)
    lines = [
        f"# Mevzuat testi puan özeti: `{label}`",
        "",
        f"Eşikler: {PASS} ve üstü Başarılı, {PARTIAL}–{PASS - 1} Kısmen başarılı, altı Başarısız.",
        "",
        "| Grup | Soru | Ortalama | Başarılı | Kısmen | Başarısız |",
        "|---|---|---|---|---|---|",
        *(row(name, ids) for name, ids in groups.items()),
        row("**Toplam**", list(scores)),
        "",
        "| Hata türü | Soru | Kayıp puan |",
        "|---|---|---|",
    ]
    lost: dict[str, list[int]] = defaultdict(list)
    for item in scores.values():
        if item.get("hata"):
            lost[str(item["hata"])].append(100 - int(item["puan"]))
    for error, values in sorted(lost.items(), key=lambda pair: -sum(pair[1])):
        lines.append(f"| {ERRORS[error]} | {len(values)} | {sum(values)} |")
    lines += [
        "",
        "| Doğru metin modele verildi mi? | Soru | Ortalama |",
        "|---|---|---|",
    ]
    by_evidence: dict[str, list[int]] = defaultdict(list)
    for test_id, item in scores.items():
        by_evidence[evidence[test_id]].append(int(item["puan"]))
    for name in ("tam", "kismi", "sayfa", "yok", "-"):
        if by_evidence[name]:
            lines.append(f"| {name} | {len(by_evidence[name])} | {mean(by_evidence[name]):.1f} |")
    return lines


def report(args: argparse.Namespace) -> int:
    path = EXCEL_DIR / f"puan_{args.label}.json"
    scores: dict[str, dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))
    records = read_records(run_path(args.label))
    references = {r["id"]: r for r in load_references()}
    unknown = {str(s["hata"]) for s in scores.values() if s.get("hata")} - ERRORS.keys()
    if unknown:
        raise SystemExit(f"Bilinmeyen hata türü: {', '.join(sorted(unknown))}")
    expected = records.keys() - (set() if args.sakli else held_out())
    if missing := expected - scores.keys():
        raise SystemExit(f"Puanı eksik: {', '.join(sorted(missing))}")
    evidence = {i: evidence_given(references[i], records[i]["turns"]) for i in scores}
    text = "\n".join(summary_lines(args.label, scores, evidence)) + "\n"
    target = EXCEL_DIR / f"ozet_{args.label}.md"
    target.write_text(text, encoding="utf-8", newline="\n")
    print(f"{text}\n→ {target}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mevzuat testi puanlaması (F13.5)")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, function in (("split", split), ("show", show), ("report", report)):
        sub = commands.add_parser(name)
        sub.set_defaults(function=function)
        if name != "split":
            sub.add_argument("--label", required=True)
            sub.add_argument("--sakli", action="store_true", help="saklı soruları da kat (F13.7)")
        if name == "show":
            sub.add_argument("--group", choices=("P", "Ö", "R", "MT", "A"))
    args = parser.parse_args(argv)
    result: int = args.function(args)
    return result


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    raise SystemExit(main())
