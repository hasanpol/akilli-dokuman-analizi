"""Doküman analizi kalite ölçümü (F11.4): hızlandırma raporu kötüleştirdi mi?

Her ayar için gerçek `AnalysisService` ile rapor yazılır (geçici veri klasörü), sonra:
  atıf          Rapordaki her "(s. N)" atfı: sayfa var mı (geçerli) ve cümlenin içerik
                kelimelerinin en az %40'ı o sayfada (±1 sayfa) geçiyor mu (destekli).
  kapsam        Doküman 4096'lık bağlama göre bölümlere ayrılır; raporda atıf alan bölümlerin
                oranı. Büyük bölüm kullanan ayar dokümanın bir kısmını atlıyorsa düşer.
  hakem         8B iki raporu karşılaştırır (A/B/eşit), sıra yanlılığına karşı iki sırayla.

Kullanım (proje kökünde):
  backend\\.venv\\Scripts\\python -m eval.runners.analysis_quality --label f11_analiz \\
      --documents isg_kanunu_6331.pdf --contexts 4096,8192
"""

import argparse
import json
import re
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.llm.base import GenerationParams, collect, messages
from app.rag.prompting import get_template
from app.rag.retrieval.lexical import turkish_lower
from app.rag.types import Page
from app.services.analysis import (
    AnalysisDone,
    AnalysisError,
    content_budget,
    split_sections,
)
from app.services.container import build_services
from eval.common import DATASETS_DIR, DOCUMENTS_DIR, RESULTS_DIR

OUT_DIR = RESULTS_DIR / "analysis_quality"
CITATION = re.compile(r"\(s\. ?(\d+)((?:\s*[,–-]\s*\d+)*)\)")
WORD = re.compile(r"[a-zçğıöşüâîû]{5,}")
JUDGE_PROMPT = """Aynı dokümanın iki analiz raporu var. Doküman: {name}.

Hangi rapor dokümanı daha DOĞRU (uydurma yok, sayılar ve yükümlülükler doğru) ve daha
KAPSAMLI (önemli konuları atlamadan) anlatıyor? Yalnızca tek kelimeyle cevap ver: A, B ya da
ESIT.

<rapor_A>
{a}
</rapor_A>

<rapor_B>
{b}
</rapor_B>"""


def document_path(name: str) -> Path:
    path = DOCUMENTS_DIR / name
    return path if path.exists() else DATASETS_DIR / "edge_cases" / name


def citation_pages(match: re.Match[str]) -> list[int]:
    numbers = [int(match.group(1))] + [int(n) for n in re.findall(r"\d+", match.group(2))]
    return numbers


def score_citations(report: str, pages: Sequence[Page]) -> dict[str, Any]:
    texts = {p.number: turkish_lower(p.text) for p in pages}
    total = valid = supported = 0
    cited: set[int] = set()
    # Cümle sonu: nokta/ünlem/soru + boşluk; ama "(s. 8)" atfındaki nokta cümle sonu değildir.
    for sentence in re.split(r"(?<=[.!?])(?<!\(s\.)\s+|\n", report):
        matches = list(CITATION.finditer(sentence))
        if not matches:
            continue
        words = set(WORD.findall(turkish_lower(CITATION.sub("", sentence))))
        for match in matches:
            for page in citation_pages(match):
                total += 1
                if page not in texts:
                    continue
                valid += 1
                cited.add(page)
                window = " ".join(texts.get(n, "") for n in (page - 1, page, page + 1))
                hits = sum(1 for w in words if w[:5] in window)
                if not words or hits / len(words) >= 0.4:
                    supported += 1
    return {
        "citations": total,
        "valid": valid,
        "supported": supported,
        "valid_ratio": round(valid / total, 3) if total else None,
        "supported_ratio": round(supported / total, 3) if total else None,
        "cited_pages": sorted(cited),
    }


def coverage(cited: Sequence[int], pages: Sequence[Page]) -> float:
    reference = split_sections(pages, content_budget(get_template("doc_notes@v1"), 4096))
    hit = sum(1 for s in reference if any(s.first_page <= p <= s.last_page for p in cited))
    return round(hit / len(reference), 3) if reference else 1.0


def run_one(name: str, num_ctx: int, notes: str = "doc_notes@v1") -> dict[str, Any]:
    import tempfile

    with tempfile.TemporaryDirectory(prefix="ada-aq-", ignore_cleanup_errors=True) as tmp:
        settings = Settings(
            data_dir=Path(tmp) / "data",
            num_ctx=num_ctx,
            analysis_notes_template=notes,
            warmup_on_start=False,
            analysis_prefetch=False,
        )
        services = build_services(settings)
        try:
            info = services.ingestion.ingest(document_path(name).read_bytes(), name)
            provider = services.models.ensure_ready(settings.default_model)
            collect(provider.stream(messages(("user", "Merhaba")), GenerationParams(max_tokens=1)))
            pages = services.ingestion.get_pages(info.id)
            start = time.perf_counter()
            report = ""
            for event in services.analysis.analyze(info.id, settings.default_model, force=True):
                if isinstance(event, AnalysisDone):
                    report = event.analysis.content
                    metrics = event.analysis.metrics
                elif isinstance(event, AnalysisError):
                    raise RuntimeError(event.message)
            elapsed = round(time.perf_counter() - start, 1)
        finally:
            services.models.shutdown()
            services.engine.dispose()
    scores = score_citations(report, pages)
    return {
        "document": name,
        "num_ctx": num_ctx,
        "notes_template": notes,
        "seconds": elapsed,
        "sections": metrics.get("sections"),
        "coverage": coverage(scores["cited_pages"], pages),
        **scores,
        "report": report,
    }


def judge(name: str, a: str, b: str) -> str:
    settings = Settings()
    services = build_services(
        settings.model_copy(update={"warmup_on_start": False, "analysis_prefetch": False})
    )
    try:
        provider = services.models.ensure_ready("ministral-8b")
        votes = []
        for first, second, label in ((a, b, ("A", "B")), (b, a, ("B", "A"))):
            prompt = messages(("user", JUDGE_PROMPT.format(name=name, a=first, b=second)))
            text, _ = collect(provider.stream(prompt, GenerationParams(max_tokens=5)))
            answer = text.strip().upper()
            if answer.startswith("A"):
                votes.append(label[0])
            elif answer.startswith("B"):
                votes.append(label[1])
            else:
                votes.append("ESIT")
        return "/".join(votes)  # ör. "A/A": iki sırada da ilk ayar (A) daha iyi
    finally:
        services.models.shutdown()
        services.engine.dispose()


def document_pages(name: str) -> list[Page]:
    """Dokümanın sayfa metinleri, uygulamanın okuma hattıyla (embedding gerekmez)."""
    from app.rag.ingestion import convert
    from app.services.ingestion import convert_options

    return list(convert(document_path(name).read_bytes(), name, convert_options(Settings())).pages)


def rescore(label: str) -> None:
    """Kaydedilmiş raporların atıf ve kapsam puanını yeniden hesaplar (model çalıştırmaz)."""
    path = OUT_DIR / f"{label}.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    cache: dict[str, list[Page]] = {}
    for r in rows:
        pages = cache.setdefault(r["document"], document_pages(r["document"]))
        scores = score_citations(r["report"], pages)
        r.update(scores, coverage=coverage(scores["cited_pages"], pages))
        print(
            f"  {r['document']} num_ctx {r['num_ctx']}: {r['seconds']} sn, {r['sections']} bölüm, "
            f"atıf {r['valid']}/{r['citations']} geçerli, {r['supported']} destekli, "
            f"kapsam {r['coverage']}, hakem {r['judge_first_vs_last']}",
            flush=True,
        )
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--label", required=True)
    parser.add_argument("--rescore", action="store_true", help="kayıtlı raporları yeniden puanla")
    parser.add_argument("--documents", default="isg_kanunu_6331.pdf")
    parser.add_argument("--contexts", default="4096,8192")
    parser.add_argument(
        "--notes",
        default="doc_notes@v1",
        help="bölüm notu şablonları, virgülle (bağlamlarla eşlenir; tek değer hepsine)",
    )
    args = parser.parse_args(argv)
    if args.rescore:
        rescore(args.label)
        return
    contexts = [int(x) for x in args.contexts.split(",")]
    rows = []
    for name in args.documents.split(","):
        notes = args.notes.split(",")
        if len(notes) == 1:
            notes *= len(contexts)
        results = [run_one(name, ctx, note) for ctx, note in zip(contexts, notes, strict=True)]
        verdict = judge(name, results[0]["report"], results[-1]["report"])
        for r in results:
            r["judge_first_vs_last"] = verdict
            rows.append(r)
            print(
                f"  {name} num_ctx {r['num_ctx']}: {r['seconds']} sn, {r['sections']} bölüm, "
                f"atıf {r['valid']}/{r['citations']} geçerli, {r['supported']} destekli, "
                f"kapsam {r['coverage']}, hakem (A={contexts[0]}, B={contexts[-1]}) {verdict}",
                flush=True,
            )
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{args.label}.json"
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Sonuç: {path}")


if __name__ == "__main__":
    main()
