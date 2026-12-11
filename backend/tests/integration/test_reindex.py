"""F2.6: ayar değişince eskimiş dokümanların algılanması ve yeniden indeksleme."""

from collections.abc import Callable

import pytest

from app import cli
from app.core.errors import OllamaUnavailableError
from app.services.ingestion import IngestionService

ServiceFactory = Callable[..., IngestionService]


def test_parcalama_degisince_yeniden_indekslenir(
    make_service: ServiceFactory, deneme_pdf: bytes, isg_pdf: bytes
) -> None:
    old = make_service()
    deneme = old.ingest(deneme_pdf, "deneme.pdf")
    old.ingest(isg_pdf, "isg.pdf")
    assert old.index_is_current()

    new = make_service(chunk_size=300, chunk_overlap=30)
    assert new.index_version != old.index_version
    assert {d.filename for d in new.stale_documents()} == {"deneme.pdf", "isg.pdf"}

    events: list[str] = []
    done = new.reindex(lambda _r, m: events.append(m))
    assert {d.filename for d in done} == {"deneme.pdf", "isg.pdf"}
    assert new.index_is_current()
    assert new.meta.get("index_version") == new.index_version
    refreshed = new.get(deneme.id)
    assert refreshed.chunk_count > 18  # 300'lük parçalar daha çok
    assert new.vectors.count(deneme.id) == refreshed.chunk_count
    assert events[-1] == "Hazır"
    assert new.reindex() == []  # ikinci kez: yapılacak iş yok


def test_yarida_kalan_reindex_kaldigi_yerden_devam_eder(
    make_service: ServiceFactory, deneme_pdf: bytes, isg_pdf: bytes
) -> None:
    old = make_service()
    old.ingest(deneme_pdf, "deneme.pdf")
    isg = old.ingest(isg_pdf, "isg.pdf")

    # Yeni embedding modeli; 2. çağrıda Ollama kapanıyor (deneme 1 paket, isg'nin 1. paketi).
    broken = make_service(fail_on_call=2, name="model-b")
    with pytest.raises(OllamaUnavailableError):
        broken.reindex()
    assert broken.get(isg.id).index_version == ""  # eskimiş sayılır
    assert broken.vectors.count(isg.id) == 0  # yarım vektör kalmaz
    assert [d.filename for d in broken.stale_documents()] == ["isg.pdf"]
    assert broken.meta.get("index_version") == old.index_version  # kütüphane sürümü değişmedi

    fixed = make_service(name="model-b")
    assert [d.filename for d in fixed.reindex()] == ["isg.pdf"]
    assert fixed.index_is_current()
    assert fixed.vectors.count(isg.id) == 168


def test_arama_yontemi_indeksi_etkilemez(make_service: ServiceFactory, deneme_pdf: bytes) -> None:
    dense = make_service(retriever="dense")
    dense.ingest(deneme_pdf, "deneme.pdf")
    hybrid = make_service(retriever="hybrid", bm25_stem=5)
    assert hybrid.index_version == dense.index_version
    assert hybrid.index_is_current()


def test_cli_status_ve_reindex(
    make_service: ServiceFactory,
    deneme_pdf: bytes,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service = make_service(name="eski-model")
    service.ingest(deneme_pdf, "deneme.pdf")
    # CLI gerçek embedder'ı kurar; burada sahte embedder'lı servisi veriyoruz.
    current = make_service()
    monkeypatch.setattr(cli, "_service", lambda: current)

    assert cli.main(["status"]) == 2
    assert "ESKİ" in capsys.readouterr().out
    assert cli.main(["reindex"]) == 0
    assert "Tamamlandı: 1 doküman, 18 parça." in capsys.readouterr().out
    assert cli.main(["status"]) == 0
    assert "İndeks güncel." in capsys.readouterr().out
