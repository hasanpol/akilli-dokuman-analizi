"""Mevzuat testinin puanlanması (F13.5): soru ayrımı, kaynak denetimi ve puan özeti.

Puanı betik vermez: cevap, referansla karşılaştırılarak elle puanlanır ve
results/mevzuat/puan_<etiket>.json dosyasına yazılır (git dışı). Biçimi:
  {"P01": {"puan": 60, "hata": "eksik", "gerekce": "..."}}

  split   Soruların yaklaşık %30'unu "saklı" ayırır (datasets/mevzuat/sakli.csv). Saklı sorular
          iyileştirme sırasında okunmaz; ilk ve son koşunun puanı yalnız en sonda verilir.
  show    Puanlanacak cevapları referanslarıyla yan yana yazar. Saklı sorular ancak --sakli ile.
  report  Puanları gruba ve hata türüne göre özetler (results/mevzuat/ozet_<etiket>.md).
  excel   Teslim tablosu (F18.3): cevapların yanına referans, sonuç, puan ve notu da yazar
          (results/mevzuat/<etiket>.xlsx). Hocanın asıl dosyası yalnız okunur.
  kontrol Kullanıcının bağımsız puanlayacağı rastgele örnek (F18.4): soru, cevap ve referans
          yazılır, ajanın puanı yazılmaz (results/mevzuat/kontrol_puan_<etiket>.xlsx).

Kullanım (proje kökünde):
  backend\\.venv\\Scripts\\python -m eval.runners.puan show --label mevzuat_temel --group P
  backend\\.venv\\Scripts\\python -m eval.runners.puan report --label mevzuat_temel
  backend\\.venv\\Scripts\\python -m eval.runners.puan excel --label mevzuat_f18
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

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from eval.common import read_csv, write_csv
from eval.runners.mevzuat import MEVZUAT_DIR
from eval.runners.referans import APPROVALS, load_references, squeeze
from eval.runners.senaryo import (
    EXCEL_DIR,
    MAIN_SHEET,
    WORKBOOK,
    _columns,
    _write_text,
    fill_workbook,
    load_scenarios,
    read_records,
    run_path,
)

SPLIT_FILE = MEVZUAT_DIR / "sakli.csv"
SPLIT_SEED = 13
HELD_OUT_RATIO = 0.3
# Ayrımdan önce cevabı okunmuş sorular (F13.3 denemesi); saklı olamazlar.
ALREADY_SEEN = frozenset({"P01", "P02", "P03", "Ö07", "MT01", "R09", "A05", "A09"})

# Kullanıcının bağımsız puanlayacağı örnek (F18.4): gruplara yaklaşık orantılı, sabit tohumlu.
REVIEW_SEED = 18
REVIEW_QUOTA = {"P": 7, "Ö": 12, "R": 2, "MT": 1, "A": 2}
UNSETTLED = frozenset({"P29"})  # referansı kesinleşmedi, puanlanmaz
# (başlık, genişlik); son üçünü kullanıcı doldurur
BLIND_COLUMNS = (
    ("Test ID", 8),
    ("Soru", 40),
    ("Beklenen davranış", 26),
    ("Uygulamanın cevabı", 65),
    ("Referans cevap", 55),
    ("Cevapta mutlaka olmalı", 32),
    ("Cevapta olmamalı", 28),
    ("Nereden (belge, madde, sayfa)", 38),
    ("Senin puanın (0–100)", 12),
    ("Referans doğru mu?", 14),
    ("Senin notun", 36),
)

# Puan → sonuç eşikleri (hocanın tablosundaki seçeneklerin adıyla)
PASS, PARTIAL = 80, 40
GUIDE_SHEET = "Kılavuz"
SCORING_NOTE = (
    "Puanlama",
    "Puanları, uygulamayı geliştiren yapay zekâ ajanı cevabı referansla karşılaştırarak verdi. "
    f"{PASS} ve üstü Başarılı, {PARTIAL}–{PASS - 1} Kısmen başarılı, altı Başarısız. "
    "Referansın onay durumu Notlar sütunundadır.",
)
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


def reference_cells(reference: Mapping[str, Any]) -> dict[str, str]:
    """Referans taslağı → hocanın tablosundaki sütunlar (boş olanlar da döner)."""
    sources = reference["kaynaklar"]
    # Aynı belge ya da madde birden çok alıntıda geçebilir; sıra bozulmadan bir kez yazılır.
    documents = dict.fromkeys(s["dosya"] for s in sources)
    articles = dict.fromkeys(f"{s['madde']} (s. {s['sayfa']})" for s in sources)
    return {
        "Referans cevap": reference["cevap"],
        "Kaynak doküman": "\n".join(documents),
        "Madde / fıkra": "\n".join(articles),
        "Zorunlu bilgiler": "\n".join(f"• {text}" for text in reference["zorunlu"]),
        "Yasak iddialar": "\n".join(f"• {text}" for text in reference["yasak"]),
        "Cevaplanabilirlik": reference["cevaplanabilir"],
        "Ek bilgi gerekli": reference.get("ek_bilgi", ""),
        "Mevzuat sürümü": reference.get("surum", ""),
    }


def note_text(score: Mapping[str, Any] | None, reference: Mapping[str, Any]) -> str:
    """Notlar sütunu: puan neden kırıldı, referansı kullanıcı onayladı mı?"""
    lines = []
    if score is None:
        lines.append("Puanlanmadı: referans cevap kesinleşmedi.")
    else:
        reason = [ERRORS[score["hata"]]] if score.get("hata") else []
        reason += [score["gerekce"]] if score.get("gerekce") else []
        if reason:
            lines.append(": ".join(reason))
    approved = reference.get("onay") == APPROVALS[0]
    lines.append("Referans onaylı." if approved else "Referans taslak, onaylanmadı.")
    return "\n".join(lines)


def add_scores(
    target: Path,
    references: Mapping[str, Mapping[str, Any]],
    scores: Mapping[str, Mapping[str, Any]],
) -> int:
    """`fill_workbook` ile cevapları yazılmış kopyaya referans ve puanı ekler."""
    if target.resolve() == WORKBOOK.resolve():
        raise ValueError("Hocanın dosyasının üstüne yazılmaz.")
    book = openpyxl.load_workbook(target)
    sheet = book[MAIN_SHEET]
    col = _columns(sheet)
    scored = 0
    for row in range(2, sheet.max_row + 1):
        test_id = str(sheet.cell(row, col["Test ID"]).value)
        reference = references.get(test_id)
        if reference is None:
            continue
        score = scores.get(test_id)
        cells = reference_cells(reference) | {"Notlar": note_text(score, reference)}
        if score is not None:
            cells["Sonuç"] = result_name(int(score["puan"]))
            sheet.cell(row, col["Puan (0–100)"]).value = int(score["puan"])
            scored += 1
        for name, text in cells.items():
            if text:
                _write_text(sheet.cell(row, col[name]), text)
    if GUIDE_SHEET in book.sheetnames:
        book[GUIDE_SHEET].append(SCORING_NOTE)
    book.save(target)
    return scored


def excel(args: argparse.Namespace) -> int:
    path = EXCEL_DIR / f"puan_{args.label}.json"
    scores: dict[str, dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))
    target = EXCEL_DIR / f"{args.label}.xlsx"
    filled = fill_workbook(WORKBOOK, target, read_records(run_path(args.label)))
    scored = add_scores(target, {r["id"]: r for r in load_references()}, scores)
    print(f"{filled} cevap, {scored} puan → {target}")
    return 0


def choose_review(ids: Iterable[str]) -> list[str]:
    """Kontrol örneği. Seçim puanlara bakmaz; yoksa ajanla kullanıcının farkı yanlı ölçülür."""
    generator = random.Random(REVIEW_SEED)
    members = sorted(set(ids) - UNSETTLED)
    chosen: list[str] = []
    for group, count in REVIEW_QUOTA.items():
        chosen += sorted(generator.sample([m for m in members if group_of(m) == group], count))
    return chosen


def write_blind(rows: Sequence[Sequence[str]], target: Path) -> None:
    """Kontrol tablosu. Var olan dosyanın üstüne yazılmaz: içinde kullanıcının puanları olabilir."""
    if target.exists():
        raise SystemExit(f"{target.name} zaten var; içinde puanların olabilir. Üstüne yazılmadı.")
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Kontrol"
    sheet.append([name for name, _ in BLIND_COLUMNS])
    for number, row in enumerate(rows, start=2):
        for column, text in enumerate(row, start=1):
            _write_text(sheet.cell(number, column), text)
    header = PatternFill("solid", fgColor="1F4E78")
    to_fill = PatternFill("solid", fgColor="FFF2CC")
    for column, (_, width) in enumerate(BLIND_COLUMNS, start=1):
        sheet.column_dimensions[sheet.cell(1, column).column_letter].width = width
    for cells in sheet.iter_rows(max_row=len(rows) + 1, max_col=len(BLIND_COLUMNS)):
        for cell in cells:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if cell.row == 1:
                cell.fill = header
                cell.font = Font(bold=True, color="FFFFFF")
            elif cell.column > len(BLIND_COLUMNS) - 3:
                cell.fill = to_fill
    score = DataValidation(type="whole", operator="between", formula1="0", formula2="100")
    score.error, score.showErrorMessage = "0 ile 100 arasında tam sayı yaz.", True
    verdict = DataValidation(type="list", formula1='"Doğru,Yanlış,Emin değilim"', allow_blank=True)
    for validation, letter in ((score, "I"), (verdict, "J")):
        sheet.add_data_validation(validation)
        validation.add(f"{letter}2:{letter}{len(rows) + 1}")
    sheet.freeze_panes = "C2"
    target.parent.mkdir(parents=True, exist_ok=True)
    book.save(target)


def _expected() -> dict[str, str]:
    """Hocanın "Beklenen davranış" sütunu."""
    sheet = openpyxl.load_workbook(WORKBOOK)[MAIN_SHEET]
    col = _columns(sheet)
    return {
        str(sheet.cell(r, col["Test ID"]).value): str(
            sheet.cell(r, col["Beklenen davranış"]).value or ""
        )
        for r in range(2, sheet.max_row + 1)
    }


def kontrol(args: argparse.Namespace) -> int:
    records = read_records(run_path(args.label))
    references = {r["id"]: r for r in load_references()}
    chosen = choose_review(references)
    if missing := [i for i in chosen if i not in records]:
        raise SystemExit(f"Koşu bitmemiş, cevabı olmayan soru: {', '.join(missing)}")
    expected = _expected()
    rows = []
    for test_id in chosen:
        turns, reference = records[test_id]["turns"], references[test_id]
        many = len(turns) > 1
        questions = [f"Tur {n}: {t['question']}" for n, t in enumerate(turns, 1)]
        answers = [f"Tur {n}: {t['answer']}" for n, t in enumerate(turns, 1)]
        rows.append(
            [
                test_id,
                "\n\n".join(questions) if many else turns[0]["question"],
                expected[test_id],
                "\n\n".join(answers) if many else turns[0]["answer"],
                reference["cevap"],
                "\n".join(f"• {text}" for text in reference["zorunlu"]),
                "\n".join(f"• {text}" for text in reference["yasak"]),
                "\n".join(
                    f"• {s['dosya']}, {s['madde']}, s. {s['sayfa']}" for s in reference["kaynaklar"]
                ),
            ]
        )
    target = EXCEL_DIR / f"kontrol_puan_{args.label}.xlsx"
    write_blind(rows, target)
    print(f"{len(rows)} soru → {target}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mevzuat testi puanlaması (F13.5)")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, function in (
        ("split", split),
        ("show", show),
        ("report", report),
        ("excel", excel),
        ("kontrol", kontrol),
    ):
        sub = commands.add_parser(name)
        sub.set_defaults(function=function)
        if name != "split":
            sub.add_argument("--label", required=True)
        if name in ("show", "report"):
            sub.add_argument("--sakli", action="store_true", help="saklı soruları da kat (F13.7)")
        if name == "show":
            sub.add_argument("--group", choices=("P", "Ö", "R", "MT", "A"))
    args = parser.parse_args(argv)
    result: int = args.function(args)
    return result


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    raise SystemExit(main())
