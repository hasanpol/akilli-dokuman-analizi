"""Üretim (cevap) ölçümü (F3.7): 63 soru, modeller ve istem sürümleri.

Ölçülen hat uygulamanın kendisidir (PLAN §5.4): her soru gerçek `ChatService` ile sorulur.
Geçici kütüphanede iki PDF vardır, kapsam ikisidir (v1 ölçümü gibi). Devam sorularında önce
önceki sorular aynı sohbette sorulur; cevapları geçmişe girer.

Alt komutlar:
  run        cevapları üretir ve otomatik etiketleri yazar → runs/<etiket>.csv
  judge      8B hakemle 0/1/2 puan verir (puan_hakem). "Yok" soruları ve yanlış "yok"
             cevapları hakeme gitmez, kuralla puanlanır.
  calibrate  hakemi v1'in ELLE puanlanmış 456 cevabında sınar (Cohen κ, toplam farkı)
  report     etiketlerin özet tablosu → generation_summary.csv + ekrana Markdown

Puan sütunları: puan_hakem (8B), puan_elle (insan; boşsa hakeminki geçerli), puan (sonuç).
Elle düzeltme için CSV'de puan_elle sütunu doldurulup `report` yeniden çalıştırılır.

Kullanım (proje kökünde):
  backend\\.venv\\Scripts\\python -m eval.runners.generation run --label gen_3b_v1 \\
      --model ministral-3b --prompt rag_chat@v1
  backend\\.venv\\Scripts\\python -m eval.runners.generation judge --labels gen_3b_v1
  backend\\.venv\\Scripts\\python -m eval.runners.generation calibrate
  backend\\.venv\\Scripts\\python -m eval.runners.generation report --labels gen_3b_v1 gen_8b_v1
"""

import argparse
import contextlib
import re
import statistics
import time
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from app.core.config import SMALL_MODEL_ID, Settings
from app.core.errors import AppError
from app.llm.base import CompletionPrompt, GenerationParams, Prompt, collect, messages
from app.llm.manager import ModelManager
from app.llm.ollama_provider import OllamaProvider
from app.rag.generation import is_not_found
from app.rag.retrieval import LlamaReranker, build_retriever
from app.services.chat import (
    ChatRequest,
    ChatService,
    DoneOut,
    ErrorOut,
    MetaEvent,
)
from app.storage.db import create_db_engine, make_session_factory
from app.storage.repositories.conversations import ConversationRepository
from eval.common import (
    QA_SETS,
    RESULTS_DIR,
    RUNS_DIR,
    QaItem,
    comma,
    git_revision,
    load_qa_set,
    parse_overrides,
    qa_set,
    read_csv,
    temporary_library,
    write_csv,
)
from eval.metrics import (
    NO_ANSWER_CATEGORY,
    RetrievedText,
    cohen_kappa,
    evidence_ranks,
    found_within,
    numbers_match,
    token_f1,
)

SUMMARY_FILE = RESULTS_DIR / "generation_summary.csv"
V1_DIR = RESULTS_DIR / "v1" / "olcumler"
V1_SCORED = (
    "baseline_3b", "istem_yumusak_3b", "istem_kaynakli_3b", "baseline_8b",
    "istem_yumusak_8b", "yumusak_k6_3b", "yumusak_k2_3b", "yumusakduz_3b",
)  # fmt: skip
JUDGE_MODEL = "ministral-8b"
SEED = 42

HEADER = [
    "no", "dokuman", "kategori", "soru", "arama_sorusu", "beklenen_cevap", "kanit",
    "kanit_kaynakta", "kaynaklar", "cevap", "durum", "yok_dedi", "atiflar", "gecersiz_atif",
    "f1", "sayi_eslesme", "ttft_ms", "llm_ttft_ms", "toplam_ms", "cevap_token", "durma",
    "puan_hakem", "puan_elle", "puan", "dayanak",
]  # fmt: skip


# ---------------------------------------------------------------- run
def _yes_no(value: bool | None) -> str:
    return "" if value is None else ("evet" if value else "hayır")


def _ask(service: ChatService, request: ChatRequest) -> tuple[str, MetaEvent, DoneOut]:
    """Soruyu sorar; dönen metin, kullanıcının sohbette gördüğü kaydedilmiş cevaptır."""
    meta: MetaEvent | None = None
    for event in service.ask(request):
        if isinstance(event, MetaEvent):
            meta = event
        elif isinstance(event, ErrorOut):
            raise RuntimeError(f"{event.code}: {event.message}")
        elif isinstance(event, DoneOut):
            assert meta is not None
            saved = service.conversations.messages(request.conversation_id)[-1]
            return saved.content.strip(), meta, event
    raise RuntimeError("Akış DoneOut olmadan bitti")


EXPERIMENT_OPTIONS = {
    "context_neighbors": "context_neighbors",
    "chunker": "chunker",
    "chunk_size": "chunk_size",
    "overlap": "chunk_overlap",
    "embedding_model": "embedding_model",
    "query_prefix": "embed_query_prefix",
}


def run(args: argparse.Namespace) -> None:
    items, documents = qa_set(args.set)
    if args.limit:
        items = items[: args.limit]
    if args.ids:
        items = [i for i in items if str(i.no) in args.ids]
    probe = Settings()
    family = ModelManager(probe).spec(args.model).family
    overrides: dict[str, Any] = {"prompt_chat" if family == "chat" else "prompt_base": args.prompt}
    if args.model == SMALL_MODEL_ID:
        overrides["prompt_chat_3b"] = args.prompt
    if args.retriever:
        overrides["retriever"] = args.retriever
    if args.embedding_backend:
        overrides["embedding_backend"] = args.embedding_backend
    if args.embedding_url:
        overrides["embedding_server_url"] = args.embedding_url
    if args.num_ctx:
        overrides["num_ctx"] = args.num_ctx
    # F11.7 deneyleri: komşu parça, parçalayıcı, embedding modeli
    for option, field in EXPERIMENT_OPTIONS.items():
        if getattr(args, option) is not None:
            overrides[field] = getattr(args, option)
    overrides.update(parse_overrides(args.option))
    rows: list[list[Any]] = []
    started = time.perf_counter()
    with temporary_library(overrides, documents) as (ingestion, settings):
        repo = ConversationRepository(make_session_factory(create_db_engine(settings.db_path)))
        manager = ModelManager(settings)
        retriever = build_retriever(
            settings,
            ingestion.vectors,
            ingestion.embedder,
            LlamaReranker(manager.reranker_url),
        )
        service = ChatService(settings, repo, retriever, manager, lambda: ingestion.index_version)
        scope = [d.id for d in ingestion.documents.list()]
        try:
            # Isınma: model belleğe yüklensin, ilk sorunun süresi şişmesin (v1 de böyle yapıyordu)
            provider = manager.ensure_ready(args.model)
            warmup: Prompt = (
                messages(("user", "Merhaba")) if family == "chat" else CompletionPrompt("Merhaba")
            )
            collect(provider.stream(warmup, GenerationParams(max_tokens=4)))
            for item in items:
                conversation = repo.create(scope=scope, model_id=args.model)
                for previous in item.previous_questions:
                    _ask(
                        service, ChatRequest(conversation.id, previous, args.model, 0.0, None, SEED)
                    )
                answer, meta, done = _ask(
                    service,
                    ChatRequest(conversation.id, item.question, args.model, 0.0, None, SEED),
                )
                rows.append(_row(item, answer, meta, done, settings.top_k))
                print(
                    f"  {item.no:>2} {done.status:<9} {done.metrics['total_ms'] / 1000:5.1f} sn  "
                    f"{answer[:70]!r}",
                    flush=True,
                )
        finally:
            manager.shutdown()
            _unload(manager, args.model)
    elapsed = time.perf_counter() - started
    write_csv(RUNS_DIR / f"{args.label}.csv", HEADER, rows)
    print(f"{args.label}: {len(rows)} soru, {elapsed / 60:.1f} dk → runs/{args.label}.csv")


def _unload(manager: ModelManager, model_id: str) -> None:
    """Ölçüm bitince Ollama modelini VRAM'den indir (sonraki ölçüm temiz başlasın)."""
    spec = manager.spec(model_id)
    if spec.provider == "ollama":
        # İndirme başarısızsa ölçüm sonucu yine geçerli.
        with contextlib.suppress(AppError):
            OllamaProvider(spec.source, manager.settings.ollama_host).unload()


def _row(item: QaItem, answer: str, meta: MetaEvent, done: DoneOut, k: int) -> list[Any]:
    retrieved = [RetrievedText(s["filename"], s["text"]) for s in meta.sources]
    evidence_found: bool | None = None
    if item.category != NO_ANSWER_CATEGORY and item.evidences:
        ranks = evidence_ranks(item.evidences, item.document, retrieved)
        evidence_found = found_within(ranks, k)
    said_no = is_not_found(answer)
    metrics = done.metrics
    auto = ""
    if item.category == NO_ANSWER_CATEGORY:
        auto = "2" if said_no else "0"
    elif said_no:
        auto = "0"  # cevabı dokümanda olan soruya "yok" (yanlış "yok")
    return [
        item.no, item.document, item.category, item.question, meta.search_query,
        item.expected_answer, item.evidence_raw, _yes_no(evidence_found),
        "; ".join(f"[{s['n']}] {s['filename']} s.{s['page']}" for s in meta.sources),
        answer.replace("\n", " ⏎ "), done.status, _yes_no(said_no),
        " ".join(map(str, done.citations)), " ".join(map(str, done.invalid_citations)),
        comma(token_f1(answer, item.expected_answer)),
        _yes_no(numbers_match(answer, item.expected_answer)),
        _ms(metrics.get("ttft_ms")), _ms(metrics.get("llm_ttft_ms")), _ms(metrics.get("total_ms")),
        metrics.get("completion_tokens") or "", metrics.get("stop_reason", ""),
        auto, "", auto, " ⏎ ".join((metrics.get("basis") or {}).values()).replace("\n", " ⏎ "),
    ]  # fmt: skip


def _ms(value: Any) -> str:
    return "" if value is None else str(round(float(value)))


# ---------------------------------------------------------------- judge
JUDGE_SYSTEM = (
    "Sen bir soru-cevap sisteminin cevaplarını puanlayan titiz ve tarafsız bir değerlendiricisin."
)
JUDGE_PROMPT = """Aşağıdaki cevabı, beklenen cevaba göre puanla.

Soru: {question}
Beklenen cevap (doğru kabul edilir): {expected}
Dokümandaki kanıt: {evidence}
Değerlendirilecek cevap: {answer}

Puanlar:
2 = Doğru ve yeterli: beklenen cevabın özünü veriyor ve onunla çelişmiyor. Farklı kelimelerle
    söylemek ya da fazladan doğru ayrıntı eklemek puanı düşürmez.
1 = Kısmen doğru: önemli bir parçası eksik ya da doğru bilginin yanında yanlış bir bilgi var.
0 = Yanlış, ilgisiz, soruyu cevaplamıyor ya da beklenenin tersini söylüyor.

Yalnızca tek satır yaz: Puan: <0, 1 ya da 2>"""
# h2: kalibrasyonda h1, insanın 1 verdiği cevapların çoğuna 2 verdi (cömert). h2 önce beklenen
# cevabın öğelerini saydırır, eksik öğeyi açıkça 1'e bağlar.
JUDGE_PROMPT_H2 = """Aşağıdaki cevabı, beklenen cevaba göre puanla.

Soru: {question}
Beklenen cevap (doğru kabul edilir): {expected}
Dokümandaki kanıt: {evidence}
Değerlendirilecek cevap: {answer}

Önce beklenen cevaptaki önemli öğeleri düşün (sayılar, süreler, koşullar, istisnalar, sayılan
maddeler, evet/hayır). Sonra puanla:
2 = Beklenen cevaptaki önemli öğelerin HEPSİ cevapta var ve hiçbiri yanlış değil.
1 = Önemli öğelerden en az biri eksik ya da yanlış, ama cevabın bir kısmı doğru.
0 = Cevap yanlış, ilgisiz, soruyu cevaplamıyor ya da beklenenin tersini söylüyor.
Fazladan doğru ayrıntı ve farklı kelimeler puanı düşürmez.

Yalnızca tek satır yaz: Puan: <0, 1 ya da 2>"""
JUDGE_PROMPTS = {"h1": JUDGE_PROMPT, "h2": JUDGE_PROMPT_H2}
_SCORE = re.compile(r"Puan\s*:\s*\**\s*([012])")


class Judge:
    def __init__(self, settings: Settings, prompt: str = "h1") -> None:
        self.template = JUDGE_PROMPTS[prompt]
        # Hakem hep Ollama'daki 8B'dir: h1/h2 kalibrasyonu ve bugüne kadarki bütün puanlar onunla
        # verildi. Uygulamanın F14'te geçtiği GGUF kullanılsa eski puanlarla karşılaştırılamaz.
        self.manager = ModelManager(
            settings.model_copy(update={"ministral_8b_model_path": None, "retriever": "dense"})
        )
        self.provider = self.manager.ensure_ready(JUDGE_MODEL)

    def score(self, question: str, expected: str, evidence: str, answer: str) -> int | None:
        prompt = messages(
            ("system", JUDGE_SYSTEM),
            (
                "user",
                self.template.format(
                    question=question,
                    expected=expected,
                    evidence=evidence or "-",
                    answer=answer.replace(" ⏎ ", "\n"),
                ),
            ),
        )
        text, _ = collect(
            self.provider.stream(
                prompt, GenerationParams(temperature=0.0, max_tokens=12, seed=SEED)
            )
        )
        found = _SCORE.search(text) or re.search(r"\b([012])\b", text)
        return int(found.group(1)) if found else None

    def close(self) -> None:
        _unload(self.manager, JUDGE_MODEL)


def judge(args: argparse.Namespace) -> None:
    judge_model = Judge(Settings(), args.judge_prompt)
    try:
        for label in args.labels:
            path = RUNS_DIR / f"{label}.csv"
            rows = read_csv(path)
            asked = 0
            for row in rows:
                if row["puan_hakem"] and not args.force:
                    pass
                elif row["kategori"] == NO_ANSWER_CATEGORY:
                    row["puan_hakem"] = "2" if row["yok_dedi"] == "evet" else "0"
                elif row["yok_dedi"] == "evet":
                    row["puan_hakem"] = "0"
                else:
                    score = judge_model.score(
                        row["soru"], row["beklenen_cevap"], row["kanit"], row["cevap"]
                    )
                    row["puan_hakem"] = "" if score is None else str(score)
                    asked += 1
                row["puan"] = row["puan_elle"] or row["puan_hakem"]
            write_csv(path, HEADER, [[row.get(h, "") for h in HEADER] for row in rows])
            print(f"{label}: hakeme {asked} cevap soruldu", flush=True)
    finally:
        judge_model.close()


# ---------------------------------------------------------------- calibrate
def calibrate(args: argparse.Namespace) -> None:
    """Hakemi v1'in elle puanlanmış cevaplarında sınar: aynı kurallar (yok → 0) + 8B."""
    human_rows = {r["no"]: r for r in read_csv(V1_DIR / "puanlama_istem.csv")}
    items = {item.no: item for item in load_qa_set()}
    judge_model = Judge(Settings(), args.judge_prompt)
    out: list[list[Any]] = []
    try:
        for config in args.configs:
            for row in read_csv(V1_DIR / f"{config}.csv"):
                human = human_rows[row["no"]][config]
                if row["kategori"] == NO_ANSWER_CATEGORY or human == "":
                    continue
                answer = row["cevap"]
                if is_not_found(answer):
                    score: int | None = 0
                else:
                    item = items[row["no"]]
                    score = judge_model.score(
                        item.question, item.expected_answer, item.evidence_raw, answer
                    )
                out.append([config, row["no"], row["kategori"], human, score, answer[:300]])
            print(f"  {config}: bitti", flush=True)
    finally:
        judge_model.close()
    calibration_file = RUNS_DIR / f"hakem_kalibrasyon_{args.judge_prompt}.csv"
    write_csv(calibration_file, ["config", "no", "kategori", "elle", "hakem", "cevap"], out)
    _calibration_report(out)


def _calibration_report(out: Sequence[Sequence[Any]]) -> None:
    pairs = [(int(r[3]), int(r[4])) for r in out if r[4] is not None and r[4] != ""]
    humans, judges = [p[0] for p in pairs], [p[1] for p in pairs]
    exact = sum(h == j for h, j in pairs) / len(pairs)
    print(f"\nKalibrasyon: {len(pairs)} cevap (puansız: {len(out) - len(pairs)})")
    print(f"  tam uyum %{exact * 100:.0f}")
    print(f"  Cohen κ {cohen_kappa(humans, judges):.2f}")
    print(f"  ağırlıklı κ (kuadratik) {cohen_kappa(humans, judges, weights='quadratic'):.2f}")
    print("  yapılandırma: elle / hakem toplamı")
    for config in dict.fromkeys(r[0] for r in out):
        chosen = [(int(r[3]), int(r[4])) for r in out if r[0] == config and r[4] not in ("", None)]
        print(f"    {config:<18} {sum(h for h, _ in chosen):>3} / {sum(j for _, j in chosen):>3}")
    matrix = {(h, j): sum(1 for p in pairs if p == (h, j)) for h in range(3) for j in range(3)}
    print("  karışıklık (satır elle, sütun hakem):")
    for h in range(3):
        print(f"    {h}: " + "  ".join(f"{matrix[(h, j)]:>3}" for j in range(3)))


# ---------------------------------------------------------------- report
def summarize(label: str) -> dict[str, Any]:
    rows = read_csv(RUNS_DIR / f"{label}.csv")
    answerable = [r for r in rows if r["kategori"] != NO_ANSWER_CATEGORY]
    no_answer = [r for r in rows if r["kategori"] == NO_ANSWER_CATEGORY]
    scored = [int(r["puan"]) for r in answerable if r["puan"] != ""]
    ttft = [float(r["ttft_ms"]) for r in rows if r["ttft_ms"]]
    total = [float(r["toplam_ms"]) for r in rows if r["toplam_ms"]]
    f1 = [float(r["f1"].replace(",", ".")) for r in answerable if r["f1"]]
    number_rows = [r for r in answerable if r["sayi_eslesme"]]
    cited = [r for r in answerable if r["yok_dedi"] != "evet"]
    by_category = {}
    for category in ("basit", "sayi", "coklu", "devam"):
        part = [int(r["puan"]) for r in answerable if r["kategori"] == category and r["puan"]]
        by_category[f"puan_{category}"] = f"{sum(part)}/{2 * len(part)}"
    return {
        "etiket": label,
        "puan": f"{sum(scored)}/{2 * len(answerable)}" if scored else "",
        "puansiz": len(answerable) - len(scored),
        **by_category,
        "yok_dogru": f"{sum(r['yok_dedi'] == 'evet' for r in no_answer)}/{len(no_answer)}",
        "yanlis_yok": f"{sum(r['yok_dedi'] == 'evet' for r in answerable)}/{len(answerable)}",
        "kanit_kaynakta": f"{sum(r['kanit_kaynakta'] == 'evet' for r in answerable)}"
        f"/{len(answerable)}",
        "ort_f1": comma(statistics.mean(f1)) if f1 else "",
        "sayi_eslesme": f"{sum(r['sayi_eslesme'] == 'evet' for r in number_rows)}"
        f"/{len(number_rows)}",
        "atifli_cevap": f"{sum(bool(r['atiflar']) for r in cited)}/{len(cited)}",
        "gecersiz_atif": sum(bool(r["gecersiz_atif"]) for r in rows),
        "durmayan": sum(r["durma"] == "length" for r in rows),
        "ttft_medyan_ms": round(statistics.median(ttft)) if ttft else "",
        "ttft_p90_ms": round(statistics.quantiles(ttft, n=10)[-1]) if len(ttft) > 1 else "",
        "toplam_ort_sn": comma(statistics.mean(total) / 1000, 1) if total else "",
    }


def report(args: argparse.Namespace) -> None:
    summaries = [summarize(label) for label in args.labels]
    header = list(summaries[0])
    write_csv(SUMMARY_FILE, ["tarih", "git", *header],
              [[datetime.now().strftime("%Y-%m-%d %H:%M"), git_revision(),
                *[s[h] for h in header]] for s in summaries])  # fmt: skip
    print("| " + " | ".join(header) + " |")
    print("|" + "---|" * len(header))
    for s in summaries:
        print("| " + " | ".join(str(s[h]) for h in header) + " |")


# ---------------------------------------------------------------- giriş
def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    p_run = commands.add_parser("run", help="cevapları üret")
    p_run.add_argument("--label", required=True)
    p_run.add_argument("--model", required=True, help="ministral-3b | ministral-8b | bilge-9b")
    p_run.add_argument("--prompt", required=True, help="ör. rag_chat@v2a, rag_base@v1")
    p_run.add_argument("--retriever", default="", help="arama yöntemi (boş: ayardaki, hybrid)")
    p_run.add_argument("--set", default="63", choices=sorted(QA_SETS), help="ölçüm seti")
    p_run.add_argument("--ids", nargs="*", default=[], help="yalnız bu sorular (deneme için)")
    p_run.add_argument("--limit", type=int, default=0, help="yalnız ilk n soru (deneme için)")
    p_run.add_argument("--embedding-backend", default="", help="ollama | llamacpp (F11)")
    p_run.add_argument("--embedding-url", default="", help="llama-server embedding adresi")
    p_run.add_argument("--num-ctx", type=int, default=0, help="bağlam boyu (0: ayardaki)")
    p_run.add_argument("--context-neighbors", type=int, help="komşu parça sayısı (F11.7a)")
    p_run.add_argument("--chunker", choices=["recursive", "sentence", "structure", "article"])
    p_run.add_argument("--chunk-size", type=int)
    p_run.add_argument("--overlap", type=int)
    p_run.add_argument("--embedding-model", help="ör. bge-m3 (F11.7c)")
    p_run.add_argument("--option", nargs="*", default=[], help="herhangi bir ayar: ad=değer")
    p_run.add_argument("--query-prefix", help="embedding sorgu öneki (F11.7c)")
    p_judge = commands.add_parser("judge", help="8B hakem puanı")
    p_judge.add_argument("--labels", nargs="+", required=True)
    p_judge.add_argument("--force", action="store_true", help="var olan hakem puanını yenile")
    p_judge.add_argument("--judge-prompt", default="h1", choices=["h1", "h2"])
    p_cal = commands.add_parser("calibrate", help="hakemi v1 elle puanlarıyla sına")
    p_cal.add_argument("--configs", nargs="+", default=list(V1_SCORED))
    p_cal.add_argument("--judge-prompt", default="h1", choices=["h1", "h2"])
    p_report = commands.add_parser("report", help="özet tablo")
    p_report.add_argument("--labels", nargs="+", required=True)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    {"run": run, "judge": judge, "calibrate": calibrate, "report": report}[args.command](args)


if __name__ == "__main__":
    main()
