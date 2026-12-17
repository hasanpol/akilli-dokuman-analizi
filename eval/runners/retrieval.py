"""Arama ölçümü (F2.3): Recall@1/2/4/6/8, MRR ve kategori kırılımı.

Ne yapar?
  1. Geçici bir klasörde, verilen ayarlarla, uygulamanın kendi yükleme servisiyle iki PDF'lik
     kütüphaneyi kurar (deneme.pdf + isg_kanunu_6331.pdf; v1 ölçümüyle aynı).
  2. 63'lük setin her sorusu için arama metnini kurar (devam sorularında önceki sorularla
     birleştirme) ve bütün kütüphanede en iyi 8 parçayı getirir.
  3. Kanıtın kaçıncı parçada geldiğine bakar; ölçütleri hesaplar.
  4. Soru soru sonuçları eval/results/runs/<etiket>.csv'ye, özeti
     eval/results/experiments.csv'ye bir satır olarak yazar.

Kullanım (proje kökünde):
  backend\\.venv\\Scripts\\python -m eval.runners.retrieval --label v2_esdeger
  ... --label boyut800 --chunk-size 800 --overlap 80 --description "parça 800/80"
  ... --label v2_esdeger --compare eval/results/v1/olcumler/baseline.csv
"""

import argparse
import time
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from app.rag.query import RULES, search_texts
from app.rag.retrieval import retrieve_merged
from eval.common import (
    QA_SETS,
    RUNS_DIR,
    QaItem,
    append_experiment,
    comma,
    git_revision,
    qa_set,
    read_csv,
    search_only,
    temporary_library,
    write_csv,
)
from eval.metrics import (
    CATEGORIES,
    K_VALUES,
    NO_ANSWER_CATEGORY,
    RetrievedText,
    evidence_ranks,
    found_within,
    mean_reciprocal_rank,
    question_rank,
    recall_at,
)

# Komut satırı seçeneği → Settings alanı. Verilmeyen seçenek ayarın varsayılanını alır.
SETTING_OPTIONS = {
    "chunk_size": "chunk_size",
    "overlap": "chunk_overlap",
    "clean": "clean_mode",
    "query_prefix": "embed_query_prefix",
    "doc_prefix": "embed_document_prefix",
    "chunker": "chunker",
    "retriever": "retriever",
    "candidates": "hybrid_candidates",
    "rrf_k": "rrf_k",
    "stem": "bm25_stem",
    "mmr_lambda": "mmr_lambda",
    "followup": "followup_rule",
    "embedding_backend": "embedding_backend",
    "embedding_url": "embedding_server_url",
    "embedding_model": "embedding_model",
}


def format_ranks(ranks: Sequence[int | None]) -> str:
    """v1 biçimi: "1, 3" ya da bulunamayan için "-"."""
    return ", ".join("-" if r is None else str(r) for r in ranks)


def run(args: argparse.Namespace) -> dict[str, Any]:
    overrides = {
        field: getattr(args, option)
        for option, field in SETTING_OPTIONS.items()
        if getattr(args, option) is not None
    }
    items, documents = qa_set(args.set)
    max_k = max(K_VALUES)
    started = time.perf_counter()
    with (
        temporary_library(overrides, documents) as (service, settings),
        search_only(service, settings) as retriever,
    ):
        k = args.k or settings.top_k
        chunk_count = service.vectors.count()
        rows = []
        measured: list[tuple[QaItem, list[int | None]]] = []
        for item in items:
            queries = search_texts(settings.followup_rule, item.previous_questions, item.question)
            search_query = queries[0]
            hits = retrieve_merged(retriever, queries, max_k)
            retrieved = [RetrievedText(h.chunk.filename, h.chunk.text) for h in hits]
            ranks: list[int | None] = []
            if item.category != NO_ANSWER_CATEGORY:
                ranks = evidence_ranks(item.evidences, item.document, retrieved)
                measured.append((item, ranks))
            top = "; ".join(
                f"{h.chunk.filename} s.{h.chunk.page} ({h.score:.3f})" for h in hits[:k]
            )
            is_measured = item.category != NO_ANSWER_CATEGORY
            rows.append(
                [
                    item.no,
                    item.document,
                    item.category,
                    item.question,
                    search_query,
                    item.evidence_raw,
                    format_ranks(ranks) if is_measured else "",
                    (question_rank(ranks) or "") if is_measured else "",
                    ("evet" if found_within(ranks, k) else "hayır") if is_measured else "",
                    top,
                ]
            )
        index_version = service.index_version
        embedder_name = service.embedder.name
        chunker_name = service.chunker.name
    elapsed = time.perf_counter() - started

    all_ranks = [r for _, r in measured]
    recalls = {x: recall_at(all_ranks, x) for x in K_VALUES}
    by_category = {
        cat: recall_at([r for it, r in measured if it.category == cat], k) for cat in CATEGORIES
    }
    mrr = mean_reciprocal_rank(all_ranks)

    print(f"{len(items)} soru ({len(measured)} ölçülen), {chunk_count} parça, {elapsed:.1f} sn")
    print("  " + "  ".join(f"R@{x}={recalls[x]:.2f}" for x in K_VALUES) + f"  MRR={mrr:.3f}")
    print("  " + "  ".join(f"{cat}@{k}={v:.2f}" for cat, v in by_category.items() if v is not None))
    missed = [it.no for it, r in measured if not found_within(r, k)]
    print(f"  @{k} bulunamayan sorular: {', '.join(missed) or 'yok'}")

    if args.compare:
        compare_with(Path(args.compare), rows)

    summary: dict[str, Any] = {
        "tarih": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "etiket": args.label,
        "aciklama": args.description,
        "git": git_revision(),
        "index_version": index_version,
        "parcalayici": chunker_name,
        "temizlik": settings.clean_mode,
        "embedding": embedder_name,
        "arama": retriever.name,
        "devam_kurali": settings.followup_rule,
        "k": k,
        "parca_sayisi": chunk_count,
        "soru_sayisi": len(measured),
        **{f"recall@{x}": comma(recalls[x]) for x in K_VALUES},
        "mrr": comma(mrr, 3),
        **{f"recall@k_{cat}": comma(v) for cat, v in by_category.items()},
        "bulunamayan@k": " ".join(missed),
        "sure_sn": comma(elapsed, 1),
    }
    if not args.no_save:
        header = [
            "no", "dokuman", "kategori", "soru", "arama_sorusu", "kanit",
            "kanit_sirasi", "soru_sirasi", f"bulundu@{k}", f"getirilen_ilk_{k}",
        ]  # fmt: skip
        path = RUNS_DIR / f"{args.label}.csv"
        write_csv(path, header, rows)
        append_experiment(summary)
        print(f"Soru soru: {path}\nÖzet: eval/results/experiments.csv")
    return summary


def compare_with(v1_path: Path, rows: list[list[Any]]) -> None:
    """Bir v1 koşusuyla soru soru karşılaştırma: arama metni ve kanıt sıraları aynı mı?"""
    v1 = {r["no"]: r for r in read_csv(v1_path)}
    same_query = same_rank = 0
    diffs = []
    for row in rows:
        old = v1.get(row[0])
        if old is None:
            continue
        same_query += old["arama_sorusu"] == row[4]
        if old["kanit_sirasi"] == row[6]:
            same_rank += 1
        else:
            diffs.append(f"    soru {row[0]}: v1 [{old['kanit_sirasi']}] → v2 [{row[6]}]")
    print(
        f"v1 karşılaştırma ({v1_path.name}): arama metni {same_query}/{len(rows)} aynı, "
        f"kanıt sırası {same_rank}/{len(rows)} aynı"
    )
    for line in diffs:
        print(line)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Arama ölçümü (Recall@k, MRR)")
    parser.add_argument("--label", required=True, help="deneyin kısa adı, ör. v2_esdeger")
    parser.add_argument("--description", default="", help="neyin değiştiği")
    parser.add_argument("--chunk-size", type=int, dest="chunk_size")
    parser.add_argument("--overlap", type=int)
    parser.add_argument("--clean", choices=["none", "basic"])
    parser.add_argument("--query-prefix", dest="query_prefix")
    parser.add_argument("--doc-prefix", dest="doc_prefix")
    parser.add_argument("--chunker", choices=["recursive", "sentence", "structure", "article"])
    parser.add_argument("--retriever", choices=["dense", "bm25", "hybrid", "mmr", "rerank"])
    parser.add_argument("--candidates", type=int, help="hibrit/MMR aday sayısı")
    parser.add_argument("--rrf-k", type=int, dest="rrf_k")
    parser.add_argument("--stem", type=int, help="BM25 kök uzunluğu (0 = kırpma)")
    parser.add_argument("--mmr-lambda", type=float, dest="mmr_lambda")
    parser.add_argument("--followup", choices=[*sorted(RULES), "both"], help="devam sorusu kuralı")
    parser.add_argument(
        "--embedding-backend", dest="embedding_backend", choices=["ollama", "llamacpp"]
    )
    parser.add_argument("--embedding-url", dest="embedding_url", help="llama-server adresi")
    parser.add_argument("--embedding-model", dest="embedding_model", help="ör. bge-m3 (F11.7c)")
    parser.add_argument("--set", default="63", choices=sorted(QA_SETS), help="ölçüm seti")
    parser.add_argument("--k", type=int, help="kategori kırılımı için k (varsayılan top_k)")
    parser.add_argument("--compare", help="soru soru karşılaştırılacak v1 koşusu (CSV)")
    parser.add_argument("--no-save", action="store_true", help="sonuçları dosyaya yazma")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    run(parse_args(argv))


if __name__ == "__main__":
    main()
