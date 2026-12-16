"""Yükleme servisi (F1.6): başarılı yükleme, tekilleştirme, geri alma, index_version."""

from collections.abc import Callable
from pathlib import Path

import pytest

from app.core.errors import (
    DocumentExistsError,
    DocumentNotFoundError,
    OcrUnavailableError,
    OllamaUnavailableError,
)
from app.rag.ingestion import fingerprint
from app.rag.retrieval import DenseRetriever
from app.services.ingestion import IngestionService

# conftest.py'deki make_service fikstürünün tipi.
ServiceFactory = Callable[..., IngestionService]


def assert_nothing_left(service: IngestionService, document_id: str) -> None:
    assert service.documents.get(document_id) is None
    assert service.vectors.count(document_id) == 0
    assert not service.files.exists(document_id)


def test_basarili_yukleme(make_service: ServiceFactory, deneme_pdf: bytes) -> None:
    service = make_service()
    events: list[tuple[float, str]] = []
    info = service.ingest(deneme_pdf, "deneme.pdf", lambda r, m: events.append((r, m)))

    assert info.status == "ready"
    assert (info.page_count, info.chunk_count) == (4, 18)  # v1 ile aynı
    assert info.index_version == service.index_version
    assert service.vectors.count(info.id) == 18
    assert service.files.read(info.id) == deneme_pdf
    assert service.meta.get("index_version") == service.index_version
    assert [d.id for d in service.list_documents()] == [info.id]

    ratios = [r for r, _ in events]
    assert ratios == sorted(ratios)
    assert ratios[0] == 0.0 and ratios[-1] == 1.0
    assert any(m.startswith("sayfa ") and m.endswith("/ 4") for _, m in events)


def test_ayni_dosya_iki_kez_eklenmez(make_service: ServiceFactory, deneme_pdf: bytes) -> None:
    service = make_service()
    service.ingest(deneme_pdf, "deneme.pdf")
    with pytest.raises(DocumentExistsError):
        service.ingest(deneme_pdf, "baska_ad.pdf")
    assert len(service.list_documents()) == 1


def test_embedding_ortada_coker_yarim_kalmaz(make_service: ServiceFactory, isg_pdf: bytes) -> None:
    service = make_service(fail_on_call=3)  # 168 parça = 6 paket; 3. pakette hata
    with pytest.raises(OllamaUnavailableError):
        service.ingest(isg_pdf, "isg.pdf")
    assert_nothing_left(service, fingerprint(isg_pdf))
    assert service.vectors.count() == 0
    assert service.meta.get("index_version") is None


def test_dosya_kaydi_coker_yarim_kalmaz(
    make_service: ServiceFactory, deneme_pdf: bytes, monkeypatch: pytest.MonkeyPatch
) -> None:
    service = make_service()

    def broken_save(_document_id: str, _data: bytes) -> Path:
        raise OSError("disk dolu")

    monkeypatch.setattr(service.files, "save", broken_save)
    with pytest.raises(OSError):
        service.ingest(deneme_pdf, "deneme.pdf")
    assert_nothing_left(service, fingerprint(deneme_pdf))


def test_metinsiz_pdf_iz_birakmaz(make_service: ServiceFactory, edge_case_dir: Path) -> None:
    service = make_service()  # OCR kapalı (conftest): taranmış PDF okunamaz
    with pytest.raises(OcrUnavailableError):
        service.ingest((edge_case_dir / "taranmis.pdf").read_bytes(), "taranmis.pdf")
    assert service.documents.list() == []


def test_yarim_kalmis_deneme_tekrar_yuklenebilir(
    make_service: ServiceFactory, deneme_pdf: bytes
) -> None:
    service = make_service()
    # Uygulama yükleme ortasında kapanmış gibi: satır "processing" kalmış.
    service.documents.create(fingerprint(deneme_pdf), "deneme.pdf", len(deneme_pdf))
    info = service.ingest(deneme_pdf, "deneme.pdf")
    assert info.status == "ready"
    assert service.vectors.count(info.id) == 18


def test_baslangicta_yarim_kalanlar_temizlenir(
    make_service: ServiceFactory, deneme_pdf: bytes, isg_pdf: bytes
) -> None:
    service = make_service()
    ready = service.ingest(deneme_pdf, "deneme.pdf")
    service.documents.create(fingerprint(isg_pdf), "isg.pdf", len(isg_pdf))
    assert service.recover_incomplete() == 1
    assert [d.id for d in service.documents.list()] == [ready.id]


def test_silme_ve_okuma(make_service: ServiceFactory, deneme_pdf: bytes) -> None:
    service = make_service()
    info = service.ingest(deneme_pdf, "deneme.pdf")

    chunks = service.get_chunks(info.id)
    assert [c.chunk_index for c in chunks] == list(range(1, 19))
    pages = service.get_pages(info.id)
    assert [p.number for p in pages] == [1, 2, 3, 4]

    service.delete(info.id)
    assert_nothing_left(service, info.id)
    with pytest.raises(DocumentNotFoundError):
        service.get(info.id)
    with pytest.raises(DocumentNotFoundError):
        service.delete(info.id)


def test_index_version_ayar_degisince_degisir(
    make_service: ServiceFactory, deneme_pdf: bytes
) -> None:
    first = make_service(name="model-a")
    first.ingest(deneme_pdf, "deneme.pdf")
    assert first.index_is_current()

    second = make_service(name="model-b")  # aynı data/, farklı embedding ayarı
    assert second.index_version != first.index_version
    assert not second.index_is_current()


def test_yogun_arama_kapsamla(
    make_service: ServiceFactory, deneme_pdf: bytes, isg_pdf: bytes
) -> None:
    service = make_service()
    deneme = service.ingest(deneme_pdf, "deneme.pdf")
    isg = service.ingest(isg_pdf, "isg.pdf")
    retriever = DenseRetriever(service.vectors, service.embedder, "l2")
    # Sahte embedder parça metninin özetini vektör yapar: metnin kendisiyle arayınca o parça
    # en üstte ve benzerliği 1 çıkmalı.
    target = service.get_chunks(isg.id)[10]
    hits = retriever.retrieve(target.text, 4)
    assert hits[0].chunk.chunk_id == target.chunk_id
    assert hits[0].score == pytest.approx(1.0, abs=1e-6)
    assert all(a.score >= b.score for a, b in zip(hits, hits[1:], strict=False))
    scoped = retriever.retrieve(target.text, 4, [deneme.id])
    assert {h.chunk.document_id for h in scoped} == {deneme.id}
    assert sorted(service.vectors.document_ids()) == sorted([deneme.id, isg.id])


def test_ayni_metinli_parcalar_bir_kez_gomulur(make_service: ServiceFactory) -> None:
    """F11.3: tekrar eden parça (başlık, kopya bölüm) bir kez embedding'e gider, ama her
    parça kendi sayfasıyla ve aynı vektörle saklanır."""
    import pymupdf

    document = pymupdf.open()
    for number in range(1, 5):
        page = document.new_page()
        page.insert_text((72, 72), "Ortak alt bilgi: Bu belge gizlidir.")
        if number % 2:
            page.insert_text((72, 120), f"Sayfa {number} kendine özgü bir cümle içerir.")
    service = make_service()
    embedder = service.embedder
    sent: list[str] = []
    original = embedder.embed_documents

    def spy(texts: list[str]) -> list[list[float]]:
        sent.extend(texts)
        return original(texts)

    object.__setattr__(embedder, "embed_documents", spy)
    info = service.ingest(document.tobytes(), "tekrar.pdf")
    stored = service.vectors.get_document_chunks(info.id)
    assert len(sent) == len(set(sent)) < len(stored)
    assert sorted({c.page for c in stored}) == [1, 2, 3, 4]
    assert service.vectors.count(info.id) == info.chunk_count == len(stored)


def test_madde_basligi_saklanir_ve_vektore_girer(
    make_service: ServiceFactory, isg_pdf: bytes
) -> None:
    """F13.6: article parçalayıcı. Başlık Chroma'da saklanır, vektör başlıklı metinden gelir."""
    service = make_service(chunker="article", chunk_size=1200, chunk_overlap=100)
    info = service.ingest(isg_pdf, "isg.pdf")
    chunks = service.get_chunks(info.id)
    assert any(c.heading.startswith("MADDE 2") for c in chunks)
    chunk = next(c for c in chunks if c.heading)
    expected = service.embedder.embed_query(f"isg | {chunk.heading} | text: {chunk.text}")
    hit = service.vectors.query(expected, 1)[0]
    assert hit.chunk.heading == chunk.heading
    assert hit.distance == pytest.approx(0.0, abs=1e-6)
