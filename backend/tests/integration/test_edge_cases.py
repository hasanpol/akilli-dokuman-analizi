"""Uç durumlar (F1.7): v1'de Hasan'ın denediği dosyalar, bu kez servis üzerinden.

v1'de: bozuk → kırmızı FileDataError ve aynı gönderideki diğer PDF'ler işlenmedi;
şifreli → ValueError; 112 sayfa → Ollama 400 (672 parça tek istekte).
v2'de: her biri doğru Türkçe hata koduyla reddedilir, iz bırakmaz, sonraki PDF etkilenmez.
"""

import time
from collections.abc import Callable
from pathlib import Path

import pytest

from app.core.config import Settings
from app.core.errors import (
    AppError,
    OcrUnavailableError,
    OllamaUnavailableError,
    PdfEncryptedError,
    PdfUnreadableError,
)
from app.rag.embedding import OllamaEmbedder
from app.services.ingestion import IngestionService, build_ingestion_service

ServiceFactory = Callable[..., IngestionService]


@pytest.mark.parametrize(
    ("filename", "error", "code"),
    [
        ("bozuk.pdf", PdfUnreadableError, "PDF_UNREADABLE"),
        ("sifreli.pdf", PdfEncryptedError, "PDF_ENCRYPTED"),
        # F10.3: taranmış PDF artık OCR'lanıyor; OCR kurulu değilse kurulumu söyleyen hata.
        ("taranmis.pdf", OcrUnavailableError, "OCR_UNAVAILABLE"),
    ],
)
def test_sorunlu_pdf_dogru_kodla_reddedilir(
    make_service: ServiceFactory,
    edge_case_dir: Path,
    filename: str,
    error: type[AppError],
    code: str,
) -> None:
    service = make_service()
    with pytest.raises(error) as info:
        service.ingest((edge_case_dir / filename).read_bytes(), filename)
    assert info.value.code == code
    assert info.value.http_status == 422
    assert service.documents.list() == []
    assert service.vectors.count() == 0


def test_bozuk_dosya_sonrakileri_engellemez(
    make_service: ServiceFactory, edge_case_dir: Path, deneme_pdf: bytes
) -> None:
    service = make_service()
    results: dict[str, str] = {}
    batch = [
        ("bozuk.pdf", (edge_case_dir / "bozuk.pdf").read_bytes()),
        ("deneme.pdf", deneme_pdf),
        ("sifreli.pdf", (edge_case_dir / "sifreli.pdf").read_bytes()),
    ]
    for name, data in batch:  # API katmanı da her dosyayı ayrı iş olarak işler (F4)
        try:
            results[name] = service.ingest(data, name).status
        except AppError as exc:
            results[name] = exc.code
    assert results == {
        "bozuk.pdf": "PDF_UNREADABLE",
        "deneme.pdf": "ready",
        "sifreli.pdf": "PDF_ENCRYPTED",
    }


def test_ollama_kapaliyken_iz_kalmaz(settings: Settings, deneme_pdf: bytes) -> None:
    # 1 numaralı portta hiçbir şey dinlemez: gerçek istemci, gerçek bağlantı hatası.
    embedder = OllamaEmbedder("embeddinggemma", "http://127.0.0.1:1")
    service = build_ingestion_service(settings, embedder)
    with pytest.raises(OllamaUnavailableError) as info:
        service.ingest(deneme_pdf, "deneme.pdf")
    assert "Ollama" in info.value.user_message
    assert service.documents.list() == []
    assert service.vectors.count() == 0


@pytest.mark.ollama
def test_gercek_ollama_ile_deneme(settings: Settings, deneme_pdf: bytes) -> None:
    service = build_ingestion_service(settings)
    info = service.ingest(deneme_pdf, "deneme.pdf")
    assert (info.page_count, info.chunk_count) == (4, 18)

    query = service.embedder.embed_query("Bu doküman ne hakkında?")
    hits = service.vectors.query(query, k=4, document_ids=[info.id])
    assert len(hits) == 4
    assert all(h.chunk.document_id == info.id for h in hits)


@pytest.mark.ollama
def test_112_sayfa_25_saniyede(settings: Settings, edge_case_dir: Path) -> None:
    """PLAN Q9: v1 19,9 sn; kabul ≤ 25 sn. v1'de tek istek Ollama'yı çökertiyordu."""
    service = build_ingestion_service(settings)
    service.embedder.embed_query("ısınma")  # modeli belleğe al; ölçüm yalnız işleme süresi
    data = (edge_case_dir / "uzun_112_sayfa.pdf").read_bytes()

    started = time.perf_counter()
    info = service.ingest(data, "uzun_112_sayfa.pdf")
    elapsed = time.perf_counter() - started

    print(f"\n112 sayfa: {elapsed:.1f} sn, {info.chunk_count} parça")
    assert (info.page_count, info.chunk_count) == (112, 672)
    assert service.vectors.count(info.id) == 672
    assert elapsed <= 25
