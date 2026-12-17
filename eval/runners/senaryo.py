"""ÇÜ mevzuat testi (F13.3): hocanın 116 senaryosunu uygulamaya sorar, Excel'i doldurur.

Ölçülen hat uygulamanın kendisidir (PLAN §5.4): 53 mevzuat belgesi geçici bir kütüphaneye
yüklenir, her soru gerçek `ChatService` ile, kapsam bütün belgeler olarak sorulur. Çok turlu
senaryoların (MT) mesajları aynı sohbette sırayla gönderilir; diğer her senaryo yeni sohbettir.

  run    Soruları sorar. Her senaryonun cevabı biter bitmez runs/<etiket>.jsonl'e yazılır;
         koşu yarıda kalırsa aynı komut kaldığı yerden sürer.
  excel  Cevap, kaynak, süre ve token'ı hocanın tablosunun KOPYASINA yazar
         (results/mevzuat/<etiket>.xlsx). Asıl dosya yalnız okunur. Puan ve sonuç sütunlarına
         dokunulmaz (F13.5).

Kullanım (proje kökünde):
  backend\\.venv\\Scripts\\python -m eval.runners.senaryo run --label mevzuat_temel
  backend\\.venv\\Scripts\\python -m eval.runners.senaryo run --label deneme --ids P01 MT01
  backend\\.venv\\Scripts\\python -m eval.runners.senaryo run --label k8 --set top_k=8
  backend\\.venv\\Scripts\\python -m eval.runners.senaryo excel --label mevzuat_temel
"""

import argparse
import json
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE

from app.llm.base import GenerationParams, collect, messages
from app.llm.manager import ModelManager
from app.rag.retrieval import LlamaReranker, build_retriever
from app.services.chat import ChatRequest, ChatService
from app.storage.db import create_db_engine, make_session_factory
from app.storage.repositories.conversations import ConversationRepository
from eval.common import (
    RESULTS_DIR,
    RUNS_DIR,
    git_revision,
    parse_overrides,
    read_csv,
    temporary_library,
)
from eval.runners.generation import SEED, _ask, _unload
from eval.runners.mevzuat import MANIFEST, MEVZUAT_DIR

WORKBOOK = MEVZUAT_DIR / "CU_RAG_Test_Senaryolari.xlsx"
HELD_OUT_FILE = MEVZUAT_DIR / "sakli.csv"  # denemelerde sorulmaz; yalnız tam koşuda
EXCEL_DIR = RESULTS_DIR / "mevzuat"
MAIN_SHEET = "Test Senaryoları"
TURNS_SHEET = "Çok Turlu Mesajlar"
MODEL = "ministral-8b"


@dataclass(frozen=True)
class Scenario:
    id: str
    area: str
    category: str
    kind: str
    messages: list[str]  # çok turluda birden fazla, diğerlerinde tek


# ---------------------------------------------------------------- Excel okuma
def _columns(sheet: Any) -> dict[str, int]:
    """Başlık adı → sütun numarası (1'den başlar)."""
    return {str(c.value).strip(): c.column for c in sheet[1] if c.value is not None}


def load_scenarios(path: Path = WORKBOOK) -> list[Scenario]:
    book = openpyxl.load_workbook(path, read_only=False)
    turns: dict[str, list[tuple[int, str]]] = {}
    for test_id, turn, text, *_ in book[TURNS_SHEET].iter_rows(min_row=2, values_only=True):
        if test_id and text:
            turns.setdefault(str(test_id), []).append((int(turn), str(text).strip()))
    sheet = book[MAIN_SHEET]
    col = _columns(sheet)
    scenarios = []
    for row in range(2, sheet.max_row + 1):

        def value(name: str, row: int = row) -> str:
            return str(sheet.cell(row, col[name]).value or "").strip()

        test_id = value("Test ID")
        if not test_id:
            continue
        chat = [text for _, text in sorted(turns.get(test_id, []))]
        scenarios.append(
            Scenario(
                id=test_id,
                area=value("Alan"),
                category=value("Kategori"),
                kind=value("Test türü"),
                messages=chat or [value("Soru / konuşma")],
            )
        )
    return scenarios


# ---------------------------------------------------------------- kayıt dosyası
def run_path(label: str) -> Path:
    return RUNS_DIR / f"{label}.jsonl"


def read_records(path: Path) -> dict[str, dict[str, Any]]:
    """Biten senaryolar. Elektrik kesintisinde yarım kalmış son satır atlanır (yeniden sorulur)."""
    records: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return records
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        records[record["id"]] = record
    return records


def append_record(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Önceki satır yarım kaldıysa yeni kayıt ona yapışmasın.
    broken = path.exists() and path.stat().st_size > 0 and not path.read_bytes().endswith(b"\n")
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(("\n" if broken else "") + json.dumps(record, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------- run
def run(args: argparse.Namespace) -> int:
    scenarios = load_scenarios(args.excel)
    if args.ids:
        unknown = set(args.ids) - {s.id for s in scenarios}
        if unknown:
            raise SystemExit(f"Tabloda olmayan Test ID: {', '.join(sorted(unknown))}")
        scenarios = [s for s in scenarios if s.id in args.ids]
        hidden = (
            {r["test_id"] for r in read_csv(HELD_OUT_FILE)} if HELD_OUT_FILE.exists() else set()
        )
        if chosen := sorted(hidden & set(args.ids)):
            raise SystemExit(f"Saklı soru denemede kullanılmaz (F13.5): {', '.join(chosen)}")
    overrides = parse_overrides(args.set)
    path = run_path(args.label)
    done = read_records(path)
    config = {"model": args.model, "overrides": overrides}
    for record in done.values():
        if record["config"] != config:
            raise SystemExit(
                f"{path.name} başka ayarlarla başlamış ({record['config']}). Yeni etiket ver."
            )
    waiting = [s for s in scenarios if s.id not in done]
    print(f"{len(scenarios)} senaryo, {len(scenarios) - len(waiting)} hazır, {len(waiting)} sırada")
    if not waiting:
        return 0

    documents = [r["dosya"] for r in read_csv(MANIFEST) if r["durum"] == "tamam"]
    revision = git_revision()
    started = time.perf_counter()
    failed = 0
    with temporary_library(overrides, documents, MEVZUAT_DIR) as (ingestion, settings):
        library = ingestion.documents.list()
        print(
            f"Kütüphane: {len(library)} belge, {sum(d.chunk_count for d in library)} parça, "
            f"{time.perf_counter() - started:.0f} sn",
            flush=True,
        )
        repo = ConversationRepository(make_session_factory(create_db_engine(settings.db_path)))
        manager = ModelManager(settings)
        retriever = build_retriever(
            settings,
            ingestion.vectors,
            ingestion.embedder,
            LlamaReranker(manager.reranker_url),
        )
        service = ChatService(settings, repo, retriever, manager, lambda: ingestion.index_version)
        scope = [d.id for d in library]
        try:
            # Isınma: model belleğe yüklensin, ilk sorunun süresi şişmesin.
            provider = manager.ensure_ready(args.model)
            collect(provider.stream(messages(("user", "Merhaba")), GenerationParams(max_tokens=4)))
            for number, scenario in enumerate(waiting, start=1):
                conversation = repo.create(scope=scope, model_id=args.model)
                try:
                    turns = [
                        _turn(service, conversation.id, text, args.model)
                        for text in scenario.messages
                    ]
                except RuntimeError as exc:
                    # Kaydedilmez: aynı komut yeniden çalışınca bu senaryo tekrar sorulur.
                    failed += 1
                    print(f"  {scenario.id:<5} HATA: {exc}", flush=True)
                    continue
                append_record(
                    path,
                    {
                        "id": scenario.id,
                        "config": config,
                        "revision": revision,
                        "index_version": ingestion.index_version,
                        "time": datetime.now().isoformat(timespec="seconds"),
                        "turns": turns,
                    },
                )
                last = turns[-1]
                print(
                    f"  {number:>3}/{len(waiting)} {scenario.id:<5} {last['status']:<9} "
                    f"{_seconds(turns):5.1f} sn  {last['answer'][:70]!r}",
                    flush=True,
                )
        finally:
            manager.shutdown()
            _unload(manager, args.model)
    minutes = (time.perf_counter() - started) / 60
    print(f"{len(waiting) - failed} senaryo, {failed} hata, {minutes:.1f} dk → {path}")
    return 1 if failed else 0


def _turn(service: ChatService, conversation_id: str, text: str, model: str) -> dict[str, Any]:
    answer, meta, done = _ask(service, ChatRequest(conversation_id, text, model, 0.0, None, SEED))
    return {
        "question": text,
        "search_query": meta.search_query,
        "prompt_version": meta.prompt_version,
        "answer": answer,
        "status": done.status,
        "citations": done.citations,
        "invalid_citations": done.invalid_citations,
        "sources": [
            {k: s[k] for k in ("n", "filename", "page", "score", "text")} for s in meta.sources
        ],
        "metrics": done.metrics,
    }


# ---------------------------------------------------------------- excel
def _seconds(turns: Sequence[dict[str, Any]]) -> float:
    return sum(float(t["metrics"].get("total_ms") or 0) for t in turns) / 1000


def _tokens(turns: Sequence[dict[str, Any]]) -> int:
    """Modelin okuduğu (istem) + yazdığı (cevap) token toplamı."""
    return sum(
        int(t["metrics"].get("prompt_tokens") or 0)
        + int(t["metrics"].get("completion_tokens") or 0)
        for t in turns
    )


def format_sources(turn: dict[str, Any]) -> str:
    """Cevapta atıf yapılan kaynaklar; atıf yoksa modele verilen parçalar, öyle olduğu yazılarak."""

    def line(source: dict[str, Any]) -> str:
        return f"[{source['n']}] {Path(source['filename']).stem}, s. {source['page']}"

    cited = [s for s in turn["sources"] if s["n"] in turn["citations"]]
    if cited:
        return "\n".join(map(line, cited))
    return "\n".join(["Cevapta atıf yok. Modele verilen parçalar:", *map(line, turn["sources"])])


def _numbered(parts: Sequence[str]) -> str:
    """Tek parça olduğu gibi; çok turluda her turun başına numarası."""
    if len(parts) == 1:
        return parts[0]
    return "\n\n".join(f"Tur {i}:\n{part}" for i, part in enumerate(parts, start=1))


def _write_text(cell: Any, text: str) -> None:
    """Metni formül sayılmadan yazar ("=" ya da "-" ile başlayan cevap olabilir)."""
    cell.value = ILLEGAL_CHARACTERS_RE.sub("", text)
    cell.data_type = "s"


def fill_workbook(source: Path, target: Path, records: dict[str, dict[str, Any]]) -> int:
    if source.resolve() == target.resolve():
        raise ValueError("Hocanın dosyasının üstüne yazılmaz.")
    book = openpyxl.load_workbook(source)
    sheet = book[MAIN_SHEET]
    col = _columns(sheet)
    filled = 0
    for row in range(2, sheet.max_row + 1):
        record = records.get(str(sheet.cell(row, col["Test ID"]).value))
        if record is None:
            continue
        turns = record["turns"]
        _write_text(sheet.cell(row, col["Ajan cevabı"]), _numbered([t["answer"] for t in turns]))
        _write_text(
            sheet.cell(row, col["Ajan kaynakları"]), _numbered([format_sources(t) for t in turns])
        )
        sheet.cell(row, col["Süre (sn)"]).value = round(_seconds(turns), 1)
        sheet.cell(row, col["Token"]).value = _tokens(turns)
        filled += 1
    sheet = book[TURNS_SHEET]
    col = _columns(sheet)
    for row in range(2, sheet.max_row + 1):
        record = records.get(str(sheet.cell(row, col["Test ID"]).value))
        if record is not None:
            turn = record["turns"][int(sheet.cell(row, col["Tur"]).value) - 1]
            _write_text(sheet.cell(row, col["Ajan cevabı"]), turn["answer"])
    target.parent.mkdir(parents=True, exist_ok=True)
    book.save(target)
    return filled


def excel(args: argparse.Namespace) -> int:
    records = read_records(run_path(args.label))
    if not records:
        raise SystemExit(f"Kayıt yok: {run_path(args.label)}")
    target = EXCEL_DIR / f"{args.label}.xlsx"
    print(f"{fill_workbook(args.excel, target, records)} satır dolduruldu → {target}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ÇÜ mevzuat testi (F13)")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, function in (("run", run), ("excel", excel)):
        sub = commands.add_parser(name)
        sub.set_defaults(function=function)
        sub.add_argument("--label", required=True)
        sub.add_argument("--excel", type=Path, default=WORKBOOK)
        if name == "run":
            sub.add_argument("--model", default=MODEL)
            sub.add_argument("--ids", nargs="*", help="yalnız bu Test ID'ler")
            sub.add_argument("--set", nargs="*", default=[], help="ayar değişikliği: ad=değer")
    args = parser.parse_args(argv)
    result: int = args.function(args)
    return result


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    raise SystemExit(main())
