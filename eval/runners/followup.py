"""Devam sorusu ölçümü (F2.7): sohbet zincirlerinde arama düzeyinde başarı.

Ne yapar?
  1. Geçici bir kütüphane kurar (iki PDF, uygulamanın yükleme servisiyle).
  2. `devam_seti.csv`'deki her zinciri bir sohbet gibi oynatır: her soruda arama metni,
     o ana kadarki kullanıcı sorularıyla `build_search_query` ile kurulur (uygulamadaki gibi).
  3. Kanıtlı sorular için kanıtın ilk k parçada gelip gelmediğine bakar.
  4. Kontrol soruları: zincir 6 ("Türkiye'nin başkenti", yok) ve zincir 7 (konu değişimi)
     birleştirilmemeli. Birleştirilirse "kontrol ihlali" olarak raporlanır.

v1 bu seti cevap düzeyinde elle puanladı (birleştirme: 8/10). Burada arama düzeyi ölçülür
(cevap düzeyi Faz 3'ün üretim ölçümünde).

Kullanım (proje kökünde):
  backend\\.venv\\Scripts\\python -m eval.runners.followup --label devam_v1 --followup v1
"""

import argparse
import time
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from app.rag.query import RULES, search_texts
from app.rag.retrieval import retrieve_merged
from eval.common import (
    DATASETS_DIR,
    RESULTS_DIR,
    RUNS_DIR,
    append_experiment,
    git_revision,
    read_csv,
    search_only,
    temporary_library,
    write_csv,
)
from eval.metrics import RetrievedText, evidence_ranks, found_within, question_rank

FOLLOWUP_EXPERIMENTS = RESULTS_DIR / "followup_experiments.csv"
CONTROL_CHAINS = {"6", "7"}  # devam sorusu OLMAYAN kontrol soruları


def run(args: argparse.Namespace) -> dict[str, Any]:
    overrides: dict[str, Any] = {"followup_rule": args.followup}
    if args.retriever:
        overrides["retriever"] = args.retriever
    rows = read_csv(DATASETS_DIR / "devam_seti.csv")
    started = time.perf_counter()
    with (
        temporary_library(overrides) as (service, settings),
        search_only(service, settings) as retriever,
    ):
        k = args.k or settings.top_k
        history: list[str] = []
        chain = None
        out_rows: list[list[str]] = []
        scored = found = merged_controls = 0
        for row in rows:
            if row["zincir"] != chain:  # yeni zincir = yeni sohbet
                chain, history = row["zincir"], []
            queries = search_texts(settings.followup_rule, history, row["soru"])
            query = queries[0]
            hits = retrieve_merged(retriever, queries, max(8, k))
            history.append(row["soru"])
            is_start = row["sira"] == "0"
            is_control = row["zincir"] in CONTROL_CHAINS and not is_start
            merged = query != row["soru"]
            ranks: list[int | None] = []
            hit = ""
            if row["kanit"] and not is_start:
                retrieved = [RetrievedText(h.chunk.filename, h.chunk.text) for h in hits]
                ranks = evidence_ranks([row["kanit"]], row["dokuman"], retrieved)
                hit = "evet" if found_within(ranks, k) else "hayır"
                if not is_control:
                    scored += 1
                    found += hit == "evet"
            rank = question_rank(ranks)
            rank_text = str(rank) if rank is not None else ("-" if ranks else "")
            if is_control and merged:
                merged_controls += 1
            out_rows.append(
                [
                    row["zincir"], row["sira"], row["soru"], query,
                    "evet" if merged else "hayır", row["kanit"],
                    rank_text, hit,
                    "; ".join(f"{h.chunk.filename} s.{h.chunk.page}" for h in hits[:k]),
                ]
            )  # fmt: skip
        retriever_name = retriever.name
    elapsed = time.perf_counter() - started
    controls = sum(1 for r in rows if r["zincir"] in CONTROL_CHAINS and r["sira"] != "0")

    print(
        f"Kural {args.followup}, arama {retriever_name}: devam @{k} {found}/{scored}, "
        f"kontrol ihlali {merged_controls}/{controls}, {elapsed:.1f} sn"
    )
    for r in out_rows:
        if r[1] != "0":
            print(f"  {r[0]}.{r[1]} [{r[7] or '-':>5}] sıra {r[6] or '-':>2}  {r[3][:90]}")

    summary: dict[str, Any] = {
        "tarih": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "etiket": args.label,
        "git": git_revision(),
        "devam_kurali": args.followup,
        "arama": retriever_name,
        "k": k,
        f"devam_bulundu@{k}": f"{found}/{scored}",
        "kontrol_ihlali": f"{merged_controls}/{controls}",
    }
    if not args.no_save:
        header = [
            "zincir", "sira", "soru", "arama_sorusu", "birlestirildi", "kanit",
            "kanit_sirasi", f"bulundu@{k}", f"getirilen_ilk_{k}",
        ]  # fmt: skip
        write_csv(RUNS_DIR / f"{args.label}.csv", header, out_rows)
        append_experiment(summary, FOLLOWUP_EXPERIMENTS)
    return summary


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Devam sorusu ölçümü (arama düzeyi)")
    parser.add_argument("--label", required=True)
    parser.add_argument("--followup", choices=[*sorted(RULES), "both"], default="both")
    parser.add_argument("--retriever", choices=["dense", "bm25", "hybrid", "mmr", "rerank"])
    parser.add_argument("--k", type=int)
    parser.add_argument("--no-save", action="store_true")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    run(parse_args(argv))


if __name__ == "__main__":
    main()
