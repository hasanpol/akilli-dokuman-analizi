"""Ölçüm betiklerinin ortak parçaları: veri setleri, geçici kütüphane, CSV yazımı.

Ölçümler gerçek data/ klasörüne asla yazmaz: kütüphane her koşuda geçici bir klasörde,
uygulamanın kendi yükleme servisiyle (`IngestionService`) kurulur. Böylece ölçülen hat,
kullanıcının kullandığı hattın kendisidir (PLAN §5.4).
"""

import csv
import subprocess
import tempfile
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.core.config import PROJECT_ROOT, Settings
from app.llm.manager import ModelManager
from app.rag.retrieval import LlamaReranker, Retriever, build_retriever
from app.services.ingestion import IngestionService, build_ingestion_service

EVAL_DIR = PROJECT_ROOT / "eval"
DATASETS_DIR = EVAL_DIR / "datasets"
DOCUMENTS_DIR = DATASETS_DIR / "documents"
RESULTS_DIR = EVAL_DIR / "results"
RUNS_DIR = RESULTS_DIR / "runs"
EXPERIMENTS_FILE = RESULTS_DIR / "experiments.csv"

# v1 ölçümündeki iki doküman, v1 ile aynı sırada eklenir.
DEFAULT_DOCUMENTS = ("deneme.pdf", "isg_kanunu_6331.pdf")
# F11.6: Word, PowerPoint, Excel ve taranmış PDF (eval/runners/multiformat.py üretir).
MULTIFORMAT_DOCUMENTS = (
    "personel_yonetmeligi.docx",
    "sulama_projesi.pptx",
    "satis_raporu.xlsx",
    "taranmis_genelge.pdf",
)
# Ölçüm setleri: ad → (soru dosyası, kütüphaneye eklenecek dokümanlar)
QA_SETS = {
    "63": ("test_seti_63.csv", DEFAULT_DOCUMENTS),
    "cok_bicim": ("test_seti_cok_bicim.csv", MULTIFORMAT_DOCUMENTS),
}


@dataclass(frozen=True)
class QaItem:
    """63'lük setin bir satırı."""

    no: str
    document: str
    category: str
    previous_questions: list[str]
    question: str
    expected_answer: str
    evidence_raw: str
    evidences: list[str]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def load_qa_set(path: Path = DATASETS_DIR / "test_seti_63.csv") -> list[QaItem]:
    items = []
    for row in read_csv(path):
        items.append(
            QaItem(
                no=row["no"],
                document=row["dokuman"],
                category=row["kategori"],
                previous_questions=[
                    q.strip() for q in row["onceki_sorular"].split(" / ") if q.strip()
                ],
                question=row["soru"],
                expected_answer=row["beklenen_cevap"],
                evidence_raw=row["kanit"],
                evidences=[e.strip() for e in row["kanit"].split("|") if e.strip()],
            )
        )
    return items


def qa_set(name: str = "63") -> tuple[list["QaItem"], tuple[str, ...]]:
    """Adı verilen ölçüm setinin soruları ve dokümanları."""
    filename, documents = QA_SETS[name]
    return load_qa_set(DATASETS_DIR / filename), documents


@contextmanager
def temporary_library(
    settings_overrides: Mapping[str, Any] | None = None,
    documents: Sequence[str] = DEFAULT_DOCUMENTS,
    directory: Path = DOCUMENTS_DIR,
) -> Iterator[tuple[IngestionService, Settings]]:
    """Geçici klasörde ayarlara göre kütüphane kurar, dokümanları ekler; sonunda siler."""
    with tempfile.TemporaryDirectory(prefix="ada-eval-", ignore_cleanup_errors=True) as tmp:
        settings = Settings(data_dir=Path(tmp) / "data", **dict(settings_overrides or {}))
        service = build_ingestion_service(settings)
        for name in documents:
            service.ingest((directory / name).read_bytes(), name)
        yield service, settings


@contextmanager
def search_only(service: IngestionService, settings: Settings) -> Iterator[Retriever]:
    """Model yüklemeden yalnız arama ölçen betikler için arayıcı. Ayar "rerank" ise yeniden
    sıralayıcının sunucusu da açılır; sonunda kapanır."""
    manager = ModelManager(settings)
    manager.ensure_reranker("")
    if settings.retriever == "rerank" and manager.reranker_url() is None:
        raise SystemExit("Yeniden sıralayıcı başlatılamadı; ölçüm onsuz yanıltıcı olur.")
    try:
        yield build_retriever(
            settings, service.vectors, service.embedder, LlamaReranker(manager.reranker_url)
        )
    finally:
        manager.shutdown()


def parse_overrides(pairs: Sequence[str]) -> dict[str, str]:
    """["top_k=8"] → {"top_k": "8"}; değer türünü Settings çevirir ve denetler.

    Değerin sonundaki boşluk korunur: embedding öneki "title: " boşlukla biter."""
    overrides = {}
    for pair in pairs:
        name, separator, value = pair.partition("=")
        if not separator:
            raise SystemExit(f"Ayar biçimi ad=değer olmalı: {pair}")
        overrides[name.strip()] = value.lstrip()
    return overrides


def comma(value: float | None, digits: int = 2) -> str:
    """0.8125 → "0,81" (Excel Türkçe ayarı ondalık virgül bekler)."""
    return "" if value is None else str(round(value, digits)).replace(".", ",")


def write_csv(path: Path, header: Sequence[str], rows: Sequence[Sequence[Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";", lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def append_experiment(row: Mapping[str, Any], path: Path = EXPERIMENTS_FILE) -> None:
    """experiments.csv'ye bir satır ekler. Yeni sütun gelirse başlık genişletilir."""
    old_rows = read_csv(path) if path.exists() else []
    header: list[str] = list(old_rows[0].keys()) if old_rows else []
    header += [key for key in row if key not in header]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=header, delimiter=";", restval="", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(old_rows)
        writer.writerow({key: row.get(key, "") for key in header})


def git_revision() -> str:
    """Ölçülen kodun commit'i (+ kaydedilmemiş değişiklik varsa "-degisik")."""
    try:
        rev = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--", "backend/app", "eval"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "?"
    return f"{rev}-degisik" if dirty else rev
