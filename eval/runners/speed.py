"""Hız ölçümü (F11.1): yükleme, embedding, sohbet ve analiz süreleri aşama aşama.

Neyi ölçer?
  ingest    Her test dokümanı için: okuma (OCR dahil), parçalama, embedding, vektör yazma ve
            uygulamanın kendi `ingest()` çağrısının toplam süresi.
  embed     112 sayfalık PDF'in parçaları üzerinde embedding paket boyu × eşzamanlı istek
            taraması. Vektörlerin bugünkü ayarla (paket 32, tek istek) aynı kalıp kalmadığı da
            ölçülür: hızlandırma sırasında arama sonucu değişmemeli.
  chat      İlk token süresi üç durumda: soğuk (bütün modeller bellekten indirilmiş, uygulama
            yeni açılmış gibi), boşta (embedding modeli Ollama'nın 5 dk'lık keep_alive'ı dolmuş
            gibi bellekten indirilmiş) ve sıcak (5 soru, medyan).
  analysis  Doküman analizinin bölüm sayısı, bölüm başına süre ve rapor süresi.

Ölçüm gerçek data/ klasörüne yazmaz: her bölüm geçici bir klasörde uygulamanın kendi
servisleriyle (`build_services`) çalışır. Sonuç eval/results/speed/<etiket>.json dosyasına
yazılır ve ekrana özet tablo basılır.

Kullanım (proje kökünde):
  backend\\.venv\\Scripts\\python -m eval.runners.speed --label f11_temel
  ... --parts ingest,embed       (yalnız seçilen bölümler)
  ... --analysis-docs isg_kanunu_6331.pdf,uzun_112_sayfa.pdf
"""

import argparse
import contextlib
import io
import json
import os
import statistics
import sys
import tempfile
import time
import urllib.request
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import ollama

from app.core.config import Settings
from app.llm.base import GenerationParams, collect, messages
from app.rag.ingestion import clean_pages, convert
from app.rag.ingestion.formats.ocr import OcrEngine, prewarm_pool
from app.services.analysis import (
    AnalysisDone,
    AnalysisError,
    AnalysisStatus,
    AnalysisToken,
)
from app.services.chat import ChatRequest, DoneOut, ErrorOut, TokenOut
from app.services.container import Services, build_services
from app.services.ingestion import convert_options
from eval.common import DATASETS_DIR, DOCUMENTS_DIR, RESULTS_DIR, git_revision

SPEED_DIR = RESULTS_DIR / "speed"
EDGE_DIR = DATASETS_DIR / "edge_cases"
CHAT_MODEL = "ministral-3b"
# Sohbet ölçümünde sorulan sorular: 63'lük setteki İSG kanunu sorularından (dokümanda var).
CHAT_QUESTIONS = (
    "İşverenin genel yükümlülükleri nelerdir?",
    "İş güvenliği uzmanı kimdir?",
    "Risk değerlendirmesi ne zaman yenilenir?",
    "Çalışanların eğitimi hakkında ne söyleniyor?",
    "İş kazası nasıl bildirilir?",
    "İşyeri hekimi hangi görevleri yapar?",
)


@dataclass(frozen=True)
class TestDocument:
    name: str
    data: Callable[[], bytes]
    note: str


def _file(path: Path) -> Callable[[], bytes]:
    return path.read_bytes


def word_document(pages: int = 10) -> bytes:
    """İSG kanununun ilk sayfalarından ~10 sayfalık bir Word dosyası üretir (her PDF sayfası
    Word'de bir sayfa, araya sayfa sonu). Gerçek bir kullanıcı dosyasının yerine geçer."""
    from docx import Document  # yalnız bu ölçümde gerekli

    converted = convert((DOCUMENTS_DIR / "isg_kanunu_6331.pdf").read_bytes(), "isg.pdf")
    document = Document()
    document.add_heading("İş Sağlığı ve Güvenliği Kanunu (özet)", level=1)
    for number, page in enumerate(converted.pages[:pages], start=1):
        for paragraph in page.text.split("\n\n"):
            if paragraph.strip():
                document.add_paragraph(" ".join(paragraph.split()))
        if number < pages:
            document.add_page_break()  # type: ignore[no-untyped-call]
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


TEST_DOCUMENTS = (
    TestDocument("uzun_112_sayfa.pdf", _file(EDGE_DIR / "uzun_112_sayfa.pdf"), "Q9 dosyası"),
    TestDocument("isg_kanunu_6331.pdf", _file(DOCUMENTS_DIR / "isg_kanunu_6331.pdf"), "28 sayfa"),
    TestDocument("isg_10_sayfa.docx", word_document, "İSG'nin ilk 10 sayfası, Word"),
    TestDocument("taranmis.pdf", _file(EDGE_DIR / "taranmis.pdf"), "4 sayfa tarama, OCR"),
)


# ---------------------------------------------------------------- yardımcılar
@contextlib.contextmanager
def temporary_services(**overrides: Any) -> Iterator[Services]:
    with tempfile.TemporaryDirectory(prefix="ada-speed-", ignore_cleanup_errors=True) as tmp:
        settings = Settings(data_dir=Path(tmp) / "data", **overrides)
        services = build_services(settings)
        try:
            yield services
        finally:
            services.models.shutdown()
            services.engine.dispose()


def seconds(start: float) -> float:
    return round(time.perf_counter() - start, 3)


def client(settings: Settings) -> Any:
    return ollama.Client(host=settings.ollama_host)


def unload_all(settings: Settings) -> None:
    """Ollama'daki bütün modelleri bellekten indirir (soğuk başlangıç)."""
    c = client(settings)
    for model in c.ps()["models"]:
        name = model["model"]
        if "embed" in name:
            c.embed(model=name, input=[], keep_alive=0)
        else:
            c.generate(model=name, prompt="", keep_alive=0)
    for _ in range(50):  # indirme eşzamansız; bitmesini bekle
        if not c.ps()["models"]:
            return
        time.sleep(0.2)


def unload_embedder(settings: Settings) -> None:
    c = client(settings)
    c.embed(model=settings.embedding_model, input=[], keep_alive=0)
    for _ in range(50):
        if not any(settings.embedding_model in m["model"] for m in c.ps()["models"]):
            return
        time.sleep(0.2)


def loaded_models(settings: Settings) -> list[dict[str, Any]]:
    return [
        {"model": m["model"], "vram_mb": round(m.get("size_vram", 0) / 2**20)}
        for m in client(settings).ps()["models"]
    ]


def ollama_version(settings: Settings) -> str:
    with urllib.request.urlopen(settings.ollama_host + "/api/version", timeout=5) as response:
        return str(json.load(response)["version"])


def environment(settings: Settings) -> dict[str, Any]:
    return {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "git": git_revision(),
        "ollama": ollama_version(settings),
        "OLLAMA_NUM_PARALLEL (bu süreçte)": os.environ.get("OLLAMA_NUM_PARALLEL", "ayarsız"),
        "embedding_model": settings.embedding_model,
        "ingest_batch_size": settings.ingest_batch_size,
        "num_ctx": settings.num_ctx,
        "cpu_count": os.cpu_count(),
    }


# ---------------------------------------------------------------- yükleme
def measure_ingest() -> list[dict[str, Any]]:
    results = []
    with temporary_services() as services:
        ingestion = services.ingestion
        options = convert_options(services.settings)
        # Isınma: embedding modeli bellekte olsun (soğuk yükleme ayrıca ölçülür).
        ingestion.embedder.embed_documents(["ısınma"])
        # Uygulama OCR süreç havuzunu açılışta ısıtır (F11.3); ölçüm de öyle başlar.
        if OcrEngine(services.settings.tessdata_dir, services.settings.ocr_languages).available:
            prewarm_pool()
        for doc in TEST_DOCUMENTS:
            data = doc.data()
            row: dict[str, Any] = {"document": doc.name, "note": doc.note, "bytes": len(data)}
            start = time.perf_counter()
            converted = convert(data, doc.name, options)
            row["convert_s"] = seconds(start)
            row["pages"] = len(converted.pages)
            row["ocr_pages"] = len(converted.ocr_pages)
            start = time.perf_counter()
            chunks = ingestion.chunker.split(clean_pages(converted.pages, ingestion.clean_mode))
            row["chunk_s"] = seconds(start)
            row["chunks"] = len(chunks)
            texts = [c.text for c in chunks]
            row["unique_chunks"] = len(set(texts))
            start = time.perf_counter()
            vectors = ingestion.embedder.embed_documents(texts)
            row["embed_s"] = seconds(start)
            start = time.perf_counter()
            ingestion.vectors.add("olcum-" + doc.name, doc.name, chunks, vectors)
            row["store_s"] = seconds(start)
            ingestion.vectors.delete_document("olcum-" + doc.name)
            # Uygulamanın kendi yolu (bütün aşamalar + dosya kaydı + veritabanı).
            start = time.perf_counter()
            info = ingestion.ingest(data, doc.name)
            row["ingest_total_s"] = seconds(start)
            ingestion.delete(info.id)
            results.append(row)
            print(
                f"  {doc.name:<22} okuma {row['convert_s']:6.2f}  parçalama {row['chunk_s']:5.2f}"
                f"  embedding {row['embed_s']:6.2f} ({row['chunks']} parça)"
                f"  yazma {row['store_s']:5.2f}  toplam {row['ingest_total_s']:6.2f} sn",
                flush=True,
            )
        # Soğuk embedding: model bellekte değilken ilk paket.
        unload_embedder(services.settings)
        start = time.perf_counter()
        ingestion.embedder.embed_documents(["soğuk başlangıç"])
        results.append({"document": "(soğuk embedding yükü)", "embed_s": seconds(start)})
        print(f"  soğuk embedding modeli yükleme + 1 metin: {results[-1]['embed_s']:.2f} sn")
    return results


# ---------------------------------------------------------------- embedding taraması
def measure_embed(batches: Sequence[int], workers: Sequence[int]) -> list[dict[str, Any]]:
    settings = Settings()
    converted = convert((EDGE_DIR / "uzun_112_sayfa.pdf").read_bytes(), "uzun.pdf")
    with temporary_services() as services:
        chunker = services.ingestion.chunker
        texts = [c.text for c in chunker.split(clean_pages(converted.pages, "none"))]
    c = client(settings)

    def embed(batch: list[str]) -> list[list[float]]:
        return [
            list(map(float, v))
            for v in c.embed(model=settings.embedding_model, input=batch)["embeddings"]
        ]

    def run(batch_size: int, worker_count: int) -> tuple[float, list[list[float]]]:
        groups = [texts[i : i + batch_size] for i in range(0, len(texts), batch_size)]
        start = time.perf_counter()
        with ThreadPoolExecutor(worker_count) as pool:
            parts = list(pool.map(embed, groups))
        return seconds(start), [v for part in parts for v in part]

    run(32, 1)  # ısınma
    _, reference = run(32, 1)
    results = []
    for batch_size in batches:
        for worker_count in workers:
            elapsed, vectors = run(batch_size, worker_count)
            diff = max(
                max(abs(a - b) for a, b in zip(v, r, strict=True))
                for v, r in zip(vectors, reference, strict=True)
            )
            results.append(
                {
                    "batch": batch_size,
                    "workers": worker_count,
                    "chunks": len(texts),
                    "seconds": elapsed,
                    "chunks_per_s": round(len(texts) / elapsed, 1),
                    "max_abs_diff_vs_32x1": diff,
                }
            )
            print(
                f"  paket {batch_size:>3} × {worker_count} istek: {elapsed:6.2f} sn "
                f"({len(texts) / elapsed:5.1f} parça/sn), en büyük fark {diff:.2e}",
                flush=True,
            )
    return results


# ---------------------------------------------------------------- sohbet
def _ask(services: Services, conversation_id: str, question: str) -> dict[str, Any]:
    start = time.perf_counter()
    first: float | None = None
    done: DoneOut | None = None
    for event in services.chat.ask(
        ChatRequest(conversation_id, question, CHAT_MODEL, 0.0, None, 42)
    ):
        if isinstance(event, TokenOut) and first is None:
            first = time.perf_counter()
        elif isinstance(event, DoneOut):
            done = event
        elif isinstance(event, ErrorOut):
            raise RuntimeError(f"{event.code}: {event.message}")
    assert done is not None
    metrics = done.metrics
    return {
        "ttft_s": round((first or time.perf_counter()) - start, 3),
        "total_s": seconds(start),
        "retrieval_ms": metrics.get("retrieval_ms"),
        "llm_ttft_ms": metrics.get("llm_ttft_ms"),
        "completion_tokens": metrics.get("completion_tokens"),
        "tokens_per_s": (
            round(metrics["completion_tokens"] / (metrics["generation_ms"] / 1000), 1)
            if metrics.get("completion_tokens") and metrics.get("generation_ms")
            else None
        ),
    }


def measure_chat() -> dict[str, Any]:
    with temporary_services() as services:
        settings = services.settings
        info = services.ingestion.ingest(
            (DOCUMENTS_DIR / "isg_kanunu_6331.pdf").read_bytes(), "isg_kanunu_6331.pdf"
        )

        def conversation() -> str:
            return services.conversations.create(scope=[info.id], model_id=CHAT_MODEL).id

        unload_all(settings)
        cold = _ask(services, conversation(), CHAT_QUESTIONS[0])
        cold["loaded_after"] = loaded_models(settings)
        print(f"  soğuk: ilk token {cold['ttft_s']:.2f} sn, toplam {cold['total_s']:.2f} sn")

        unload_embedder(settings)
        idle = _ask(services, conversation(), CHAT_QUESTIONS[1])
        print(f"  boşta (embedding düşmüş): ilk token {idle['ttft_s']:.2f} sn")

        warm = [_ask(services, conversation(), q) for q in CHAT_QUESTIONS[1:]]
        ttfts = [w["ttft_s"] for w in warm]
        totals = [w["total_s"] for w in warm]
        speeds = [w["tokens_per_s"] for w in warm if w["tokens_per_s"]]
        summary = {
            "ttft_median_s": round(statistics.median(ttfts), 3),
            "total_median_s": round(statistics.median(totals), 3),
            "tokens_per_s_median": round(statistics.median(speeds), 1) if speeds else None,
            "retrieval_ms_median": statistics.median(w["retrieval_ms"] or 0 for w in warm),
        }
        print(
            f"  sıcak (5 soru): ilk token medyan {summary['ttft_median_s']:.2f} sn, toplam "
            f"medyan {summary['total_median_s']:.2f} sn, {summary['tokens_per_s_median']} token/sn"
        )
        return {"cold": cold, "idle_embedder": idle, "warm": warm, "warm_summary": summary}


# ---------------------------------------------------------------- analiz
def measure_analysis(documents: Sequence[str]) -> list[dict[str, Any]]:
    results = []
    with temporary_services() as services:
        for name in documents:
            path = DOCUMENTS_DIR / name if (DOCUMENTS_DIR / name).exists() else EDGE_DIR / name
            info = services.ingestion.ingest(path.read_bytes(), name)
            # Isınma: model yükü analiz süresine sayılmasın.
            provider = services.models.ensure_ready(CHAT_MODEL)
            collect(provider.stream(messages(("user", "Merhaba")), GenerationParams(max_tokens=2)))
            marks: list[tuple[str, float]] = []
            metrics: dict[str, Any] = {}
            tokens = 0
            start = time.perf_counter()
            for event in services.analysis.analyze(info.id, CHAT_MODEL, force=True):
                if isinstance(event, AnalysisStatus):
                    marks.append((event.message, time.perf_counter()))
                elif isinstance(event, AnalysisToken):
                    tokens += 1
                elif isinstance(event, AnalysisError):
                    raise RuntimeError(f"{event.code}: {event.message}")
                elif isinstance(event, AnalysisDone):
                    metrics = event.analysis.metrics
            total = seconds(start)
            end = time.perf_counter()
            stamps = [t for _, t in marks] + [end]
            durations = {
                message: round(stamps[i + 1] - t, 2) for i, (message, t) in enumerate(marks)
            }
            reading = [d for m, d in durations.items() if "okunuyor" in m]
            row = {
                "document": name,
                "pages": metrics.get("pages"),
                "sections": metrics.get("sections"),
                "total_s": total,
                "section_mean_s": round(statistics.mean(reading), 2) if reading else None,
                "section_max_s": max(reading) if reading else None,
                "report_s": next((d for m, d in durations.items() if "Rapor" in m), None),
                "condense_s": sum(d for m, d in durations.items() if "birleştiriliyor" in m),
                "report_tokens": tokens,
                "content_chars": metrics.get("content_chars"),
            }
            results.append(row)
            print(
                f"  {name}: {row['pages']} sayfa, {row['sections']} bölüm, toplam {total:.1f} sn"
                f" (bölüm ort. {row['section_mean_s']} sn, rapor {row['report_s']} sn)",
                flush=True,
            )
    return results


# ---------------------------------------------------------------- uygulama (F11.2+)
def _http(method: str, url: str, body: Any = None, files: tuple[str, bytes] | None = None) -> Any:
    headers: dict[str, str] = {}
    data: bytes | None = None
    if files is not None:
        boundary = "adaolcumsiniri"
        name, content = files
        data = (
            (
                f'--{boundary}\r\nContent-Disposition: form-data; name="files"; '
                f'filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n'
            ).encode()
            + content
            + f"\r\n--{boundary}--\r\n".encode()
        )
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=600) as response:
        raw = response.read()
    return json.loads(raw) if raw and raw[:1] in (b"{", b"[") else raw


def _first_token(base: str, conversation: str, question: str) -> tuple[float, float]:
    """Soruyu gönderir; (ilk token süresi, toplam süre) sn. Arayüzün yaptığı gibi SSE okur."""
    request = urllib.request.Request(
        f"{base}/api/conversations/{conversation}/messages",
        data=json.dumps({"content": question}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    start = time.perf_counter()
    first: float | None = None
    with urllib.request.urlopen(request, timeout=600) as response:
        for line in response:
            if line.startswith(b"event: token") and first is None:
                first = time.perf_counter() - start
    return round(first or -1.0, 3), seconds(start)


def measure_app(idle_minutes: float, port: int = 8765) -> dict[str, Any]:
    """Gerçek uygulama: açılış → 20 sn sonra Word yükle ("Hazır"a kadar, arayüzün 0,4 sn'lik
    yoklamasıyla) → ilk soru. İstenirse boşta bekleyip bir soru daha. Önden analiz kapalı
    (yalnız ısınmanın etkisi ölçülsün). Sunucu bu betiğin kendi sürecidir, sonunda kapatılır."""
    import subprocess

    settings = Settings()
    unload_all(settings)
    base = f"http://127.0.0.1:{port}"
    result: dict[str, Any] = {}
    with tempfile.TemporaryDirectory(prefix="ada-app-", ignore_cleanup_errors=True) as tmp:
        env = dict(
            os.environ,
            ADA_DATA_DIR=str(Path(tmp) / "data"),
            ADA_ANALYSIS_PREFETCH="false",
            PYTHONIOENCODING="utf-8",
        )
        backend = Path(__file__).resolve().parents[2] / "backend"
        started = time.perf_counter()
        server = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "--factory",
                "app.main:create_app",
                "--port",
                str(port),
                "--log-level",
                "warning",
            ],
            cwd=backend,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            while True:
                try:
                    _http("GET", base + "/api/health")
                    break
                except OSError:
                    time.sleep(0.2)
            result["health_s"] = seconds(started)
            time.sleep(max(0.0, 20 - (time.perf_counter() - started)))
            result["loaded_at_20s"] = loaded_models(settings)
            upload = time.perf_counter()
            jobs = _http(
                "POST", base + "/api/documents", files=("isg_10_sayfa.docx", word_document())
            )
            job = jobs[0]["id"]
            while (state := _http("GET", f"{base}/api/jobs/{job}"))["status"] not in (
                "done",
                "failed",
            ):
                time.sleep(0.4)
            result["upload_to_ready_s"] = seconds(upload)
            result["upload_status"] = state["status"]
            conversation = _http(
                "POST", base + "/api/conversations", {"scope": [state["document_id"]]}
            )["id"]
            ttft, total = _first_token(base, conversation, CHAT_QUESTIONS[0])
            result["first_question"] = {"ttft_s": ttft, "total_s": total}
            print(
                f"  sunucu hazır {result['health_s']:.1f} sn · Word yükleme → Hazır "
                f"{result['upload_to_ready_s']:.2f} sn · ilk soru ilk token {ttft:.2f} sn",
                flush=True,
            )
            result["expires"] = {
                m["model"]: m.get("expires_at") for m in client(settings).ps()["models"]
            }
            if idle_minutes > 0:
                time.sleep(idle_minutes * 60)
                result["loaded_after_idle"] = loaded_models(settings)
                ttft, total = _first_token(base, conversation, CHAT_QUESTIONS[2])
                result["after_idle"] = {"minutes": idle_minutes, "ttft_s": ttft, "total_s": total}
                print(f"  {idle_minutes:g} dk boşta sonra ilk token {ttft:.2f} sn", flush=True)
        finally:
            server.terminate()
            server.wait(10)
    return result


def measure_prefetch(port: int = 8766) -> dict[str, Any]:
    """F11.5 önden analiz, gerçek uygulamayla: İSG (28 sayfa) yüklenir; analiz arka planda
    başlayınca bir soru sorulur (sohbet analizi durdurmalı, ilk token sıcak değerden en çok
    0,3 sn kötü olmalı); sonra analizin kendiliğinden "hazır" olması beklenir (H5).
    Karşılaştırma için analiz bittikten sonra sıcak bir soru daha sorulur."""
    import subprocess

    settings = Settings()
    unload_all(settings)
    base = f"http://127.0.0.1:{port}"
    result: dict[str, Any] = {}
    with tempfile.TemporaryDirectory(prefix="ada-pre-", ignore_cleanup_errors=True) as tmp:
        env = dict(os.environ, ADA_DATA_DIR=str(Path(tmp) / "data"), PYTHONIOENCODING="utf-8")
        backend = Path(__file__).resolve().parents[2] / "backend"
        server = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "--factory", "app.main:create_app",
             "--port", str(port), "--log-level", "warning"],
            cwd=backend, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )  # fmt: skip
        try:
            started = time.perf_counter()
            while True:
                try:
                    _http("GET", base + "/api/health")
                    break
                except OSError:
                    time.sleep(0.2)
            time.sleep(max(0.0, 20 - (time.perf_counter() - started)))  # ısınma bitsin
            name = "isg_kanunu_6331.pdf"
            upload = time.perf_counter()
            job = _http(
                "POST", base + "/api/documents", files=(name, (DOCUMENTS_DIR / name).read_bytes())
            )[0]["id"]
            while (state := _http("GET", f"{base}/api/jobs/{job}"))["status"] not in (
                "done",
                "failed",
            ):
                time.sleep(0.2)
            document = state["document_id"]
            result["upload_to_ready_s"] = seconds(upload)

            def analysis_state() -> str:
                return str(_http("GET", f"{base}/api/documents/{document}")["analysis_state"])

            while analysis_state() != "running":
                time.sleep(0.2)
            result["analysis_started_after_upload_s"] = seconds(upload)
            time.sleep(2.0)  # bir bölüm notunun ortası
            conversation = _http("POST", base + "/api/conversations", {"scope": [document]})["id"]
            ttft, total = _first_token(base, conversation, CHAT_QUESTIONS[0])
            result["during_prefetch"] = {"ttft_s": ttft, "total_s": total}
            print(f"  analiz sürerken soru: ilk token {ttft:.2f} sn", flush=True)
            while (current := analysis_state()) != "ready":
                if current == "none":
                    raise RuntimeError("önden analiz yapılmadı")
                time.sleep(0.5)
            result["analysis_ready_after_upload_s"] = seconds(upload)
            ttft, total = _first_token(base, conversation, CHAT_QUESTIONS[1])
            result["warm_after"] = {"ttft_s": ttft, "total_s": total}
            print(
                f"  yüklemeden {result['analysis_ready_after_upload_s']:.0f} sn sonra analiz "
                f"hazır · sıcak soru ilk token {ttft:.2f} sn",
                flush=True,
            )
        finally:
            server.terminate()
            server.wait(10)
    return result


# ---------------------------------------------------------------- giriş
def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--label", required=True)
    parser.add_argument("--parts", default="ingest,embed,chat,analysis")
    parser.add_argument("--batches", default="16,32,64,128")
    parser.add_argument("--workers", default="1,2,4")
    parser.add_argument("--analysis-docs", default="isg_kanunu_6331.pdf,uzun_112_sayfa.pdf")
    parser.add_argument("--idle-minutes", type=float, default=0.0, help="app: boşta bekleme")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    parts = set(args.parts.split(","))
    out: dict[str, Any] = {"label": args.label, "environment": environment(Settings())}
    if "ingest" in parts:
        print("Yükleme:")
        out["ingest"] = measure_ingest()
    if "embed" in parts:
        print("Embedding taraması (112 sayfa):")
        out["embed"] = measure_embed(
            [int(x) for x in args.batches.split(",")], [int(x) for x in args.workers.split(",")]
        )
    if "chat" in parts:
        print("Sohbet:")
        out["chat"] = measure_chat()
    if "analysis" in parts:
        print("Analiz:")
        out["analysis"] = measure_analysis(args.analysis_docs.split(","))
    if "app" in parts:
        print("Uygulama (açılış, yükleme, ilk soru):")
        out["app"] = measure_app(args.idle_minutes)
    if "prefetch" in parts:
        print("Önden analiz (gerçek uygulama):")
        out["prefetch"] = measure_prefetch()
    SPEED_DIR.mkdir(parents=True, exist_ok=True)
    path = SPEED_DIR / f"{args.label}.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(f"Sonuç: {path.relative_to(RESULTS_DIR.parent.parent)}")


if __name__ == "__main__":
    main()
