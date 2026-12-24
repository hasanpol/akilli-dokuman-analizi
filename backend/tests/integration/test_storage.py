"""F1.4: SQLite şeması ve depolar, dosya deposu, Chroma adaptörü (hepsi geçici klasörde)."""

from datetime import UTC, datetime, timedelta, timezone

import pytest
from sqlalchemy import inspect
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.errors import DocumentNotFoundError
from app.rag.types import Chunk
from app.storage.db import SCHEMA_VERSION, create_db_engine, init_db, make_session_factory
from app.storage.file_store import FileStore
from app.storage.models import Conversation
from app.storage.repositories.conversations import ConversationRepository
from app.storage.repositories.documents import DocumentRepository
from app.storage.repositories.meta import MetaRepository
from app.storage.vector_store import VectorStore

DOC_A = "aaaaaaaaaaaaaaaa"
DOC_B = "bbbbbbbbbbbbbbbb"


@pytest.fixture
def sessions(settings: Settings) -> sessionmaker[Session]:
    engine = create_db_engine(settings.db_path)
    init_db(engine)
    return make_session_factory(engine)


# ---------------- SQLite ----------------


def test_sema_tum_tablolari_olusturur(settings: Settings, sessions: sessionmaker[Session]) -> None:
    engine = create_db_engine(settings.db_path)
    tables = set(inspect(engine).get_table_names())
    assert {
        "documents",
        "ingestion_jobs",
        "conversations",
        "messages",
        "query_logs",
        "meta",
    } <= tables
    assert MetaRepository(sessions).get("schema_version") == SCHEMA_VERSION


def test_init_db_iki_kez_calisabilir(settings: Settings) -> None:
    engine = create_db_engine(settings.db_path)
    init_db(engine)
    init_db(engine)  # açılışta her seferinde çağrılır; hata vermemeli


def test_dokuman_deposu_ekle_guncelle_listele_sil(sessions: sessionmaker[Session]) -> None:
    repo = DocumentRepository(sessions)
    repo.create(DOC_A, "deneme.pdf", 1234)
    repo.create(DOC_B, "isg.pdf", 5678)
    info = repo.get(DOC_A)
    assert info is not None
    assert (info.filename, info.status) == ("deneme.pdf", "processing")

    repo.update(DOC_A, status="ready", page_count=4, chunk_count=18, index_version="v")
    ready = repo.list(status="ready")
    assert [d.id for d in ready] == [DOC_A]
    assert ready[0].chunk_count == 18
    assert {d.id for d in repo.list()} == {DOC_A, DOC_B}

    assert repo.delete(DOC_A) is True
    assert repo.delete(DOC_A) is False
    assert not repo.exists(DOC_A)


def test_meta_deposu(sessions: sessionmaker[Session]) -> None:
    meta = MetaRepository(sessions)
    assert meta.get("index_version") is None
    meta.set("index_version", "abc")
    meta.set("index_version", "def")
    assert meta.get("index_version") == "def"


# ---------------- Dosya deposu ----------------


def test_dosya_deposu(settings: Settings) -> None:
    store = FileStore(settings.documents_dir)
    store.save(DOC_A, b"%PDF-1.7 icerik")
    assert store.exists(DOC_A)
    assert store.read(DOC_A) == b"%PDF-1.7 icerik"
    store.delete(DOC_A)
    store.delete(DOC_A)  # ikinci silme hata vermez
    with pytest.raises(DocumentNotFoundError):
        store.read(DOC_A)


@pytest.mark.parametrize("bad_id", ["../../etc/passwd", "ABCDEF0123456789", "kisa", ""])
def test_dosya_deposu_gecersiz_kimligi_reddeder(settings: Settings, bad_id: str) -> None:
    with pytest.raises(ValueError):
        FileStore(settings.documents_dir).path(bad_id)


# ---------------- Chroma ----------------


def _chunks(n: int, page: int = 1) -> list[Chunk]:
    return [Chunk(index=i, page=page, text=f"parça {i}") for i in range(1, n + 1)]


def test_vektor_deposu_ekle_ara_filtrele_sil(settings: Settings) -> None:
    store = VectorStore(settings.chroma_dir)
    assert store.distance == "l2"
    store.add(DOC_A, "a.pdf", _chunks(2), [[1.0, 0.0], [0.0, 1.0]])
    store.add(DOC_B, "b.pdf", _chunks(1, page=7), [[0.9, 0.1]])
    assert store.count() == 3
    assert store.count(DOC_A) == 2

    hits = store.query([1.0, 0.0], k=2)
    assert [h.chunk.chunk_id for h in hits] == [f"{DOC_A}_1", f"{DOC_B}_1"]
    assert hits[0].distance < hits[1].distance

    only_b = store.query([1.0, 0.0], k=3, document_ids=[DOC_B])
    assert [(h.chunk.document_id, h.chunk.page, h.chunk.filename) for h in only_b] == [
        (DOC_B, 7, "b.pdf")
    ]
    assert store.query([1.0, 0.0], k=3, document_ids=[]) == []

    store.delete_document(DOC_A)
    assert store.count() == 1
    assert store.count(DOC_A) == 0


def test_parcalar_pdf_sirasiyla_doner(settings: Settings) -> None:
    store = VectorStore(settings.chroma_dir)
    chunks = _chunks(12)
    store.add(DOC_A, "a.pdf", list(reversed(chunks)), [[float(i), 1.0] for i in range(12)])
    assert [c.chunk_index for c in store.get_document_chunks(DOC_A)] == list(range(1, 13))


def test_kimlikle_parca_getirme(settings: Settings) -> None:
    """Komşu parça genişletmesi (F11.7a) parçaları kimlikle ister; olmayan kimlik atlanır."""
    store = VectorStore(settings.chroma_dir)
    store.add(DOC_A, "a.pdf", _chunks(3), [[1.0, 0.0]] * 3)
    found = store.get_chunks([f"{DOC_A}_2", f"{DOC_A}_9"])
    assert list(found) == [f"{DOC_A}_2"]
    assert (found[f"{DOC_A}_2"].text, found[f"{DOC_A}_2"].chunk_index) == ("parça 2", 2)
    assert store.get_chunks([]) == {}


def test_vektor_deposu_kalici(settings: Settings) -> None:
    VectorStore(settings.chroma_dir).add(DOC_A, "a.pdf", _chunks(3), [[1.0, 0.0]] * 3)
    reopened = VectorStore(settings.chroma_dir)  # uygulama kapanıp açılmış gibi
    assert reopened.count(DOC_A) == 3


def test_parca_ve_vektor_sayisi_esit_olmali(settings: Settings) -> None:
    with pytest.raises(ValueError):
        VectorStore(settings.chroma_dir).add(DOC_A, "a.pdf", _chunks(2), [[1.0, 0.0]])


def test_tek_yazma_sinirindan_buyuk_dokuman(settings: Settings) -> None:
    """F16.1: Chroma tek seferde 5461 kayıt alıyordu, büyük Excel dosyası yüklenemiyordu."""
    store = VectorStore(settings.chroma_dir)
    count = store.max_batch_size + 10
    store.add("d1", "büyük.xlsx", _chunks(count), [[float(i), 1.0] for i in range(count)])
    assert store.count("d1") == count
    # ikinci paketin ilk parçası kendi vektörüyle yazılmış (parça no 1'den, vektör 0'dan başlar)
    first = store.max_batch_size
    assert [h.chunk.chunk_index for h in store.query([float(first), 1.0], k=1)] == [first + 1]
    assert [c.chunk_index for c in store.get_document_chunks("d1")] == list(range(1, count + 1))
    store.delete_document("d1")
    assert store.count() == 0


def test_zamanlar_saat_dilimiyle_geri_okunur(settings: Settings) -> None:
    """SQLite saat dilimi saklamaz; okunan zaman yine UTC etiketli olmalı (F4.4)."""
    engine = create_db_engine(settings.db_path)
    init_db(engine)
    repo = ConversationRepository(make_session_factory(engine))
    created = repo.create()
    again = repo.get(created.id)
    assert again.created_at.tzinfo is not None
    assert again.created_at.utcoffset() == timedelta(0)
    assert abs((again.created_at - datetime.now(UTC)).total_seconds()) < 60
    # Yerel saatle (+03:00) verilen zaman da aynı anı gösterir.
    istanbul = datetime(2026, 12, 11, 22, 16, 10, tzinfo=timezone(timedelta(hours=3)))
    repo.update(created.id, title="x")
    with make_session_factory(engine)() as session, session.begin():
        row = session.get(Conversation, created.id)
        assert row is not None
        row.created_at = istanbul
    assert repo.get(created.id).created_at == istanbul
    engine.dispose()
