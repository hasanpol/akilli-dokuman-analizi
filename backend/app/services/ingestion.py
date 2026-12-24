"""Doküman yükleme servisi (F1.6, F10.3).

Bir dokümanın yolculuğu:
  1. Parmak izi → zaten varsa `DocumentExistsError` (aynı dosya iki kez eklenmez).
  2. Oku (F10: her biçim `formats.convert` ile önizleme PDF'i + sayfa metinlerine çevrilir,
     taranmış sayfalar OCR'lanır) → temizle → parçala. Buraya kadar hiçbir şey kaydedilmez;
     bozuk, şifreli ya da metinsiz dosya iz bırakmadan reddedilir.
  3. Veritabanına "processing" satırı açılır. Parçalar paket paket vektöre çevrilip
     Chroma'ya yazılır; her paketten sonra ilerleme bildirilir ("sayfa X / Y").
  4. Önizleme PDF'i, (PDF değilse) orijinal dosya ve sayfa metinleri saklanır; satır "ready"
     olur, biçim bilgisi ve `index_version` yazılır.
  5. 3. ve 4. adımda herhangi bir hata olursa (Ollama kapandı, disk doldu, iptal...) o ana
     kadar yazılan her şey geri alınır: yarım doküman kalmaz (PLAN A5, Q9).

v1 farkı: v1'de 672 parça tek istekte gönderiliyordu ve 112 sayfalık PDF Ollama'yı
çökertiyordu; burada paketleme var. Kütüphane listesi SQLite'tan gelir.
"""

import hashlib
import logging
from collections.abc import Callable
from dataclasses import dataclass, field

from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.errors import (
    DocumentExistsError,
    DocumentNoTextError,
    DocumentNotFoundError,
    PdfNoTextError,
)
from app.rag.embedding import Embedder, build_embedder
from app.rag.ingestion import (
    Chunker,
    ConvertOptions,
    build_chunker,
    clean_pages,
    convert,
    fingerprint,
    load_pdf,
)
from app.rag.ingestion.formats import extension_of
from app.rag.types import Chunk, Page, StoredChunk, chunk_title
from app.storage.db import create_db_engine, init_db, make_session_factory
from app.storage.file_store import FileStore
from app.storage.repositories.documents import DocumentInfo, DocumentRepository
from app.storage.repositories.meta import MetaRepository
from app.storage.table_store import TableStore
from app.storage.vector_store import VectorStore

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[float, str], None]

INDEX_VERSION_KEY = "index_version"
# Okuma (OCR dahil) ilerleme çubuğunun ilk %30'unu, embedding gerisini kullanır.
CONVERT_SHARE = 0.3


def unit_name(kind: str) -> str:
    """Atıf biriminin adı: slaytta "slayt", diğer biçimlerde "sayfa"."""
    return "slayt" if kind == "pptx" else "sayfa"


def compute_index_version(chunker_name: str, embedder_name: str, clean_mode: str) -> str:
    """Parçalama + embedding + temizlik ayarlarının kısa özeti.

    Bu ayarlardan biri değişirse eski vektörler yeni sorgularla uyumsuz olur; uygulama bunu
    özet farkından anlar ve yeniden indekslemeyi önerir (F2.6).
    """
    raw = f"{chunker_name}|{embedder_name}|clean={clean_mode}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def _no_progress(_ratio: float, _message: str) -> None:
    return None


@dataclass(frozen=True)
class IngestionService:
    documents: DocumentRepository
    meta: MetaRepository
    files: FileStore
    vectors: VectorStore
    embedder: Embedder
    chunker: Chunker
    clean_mode: str = "none"
    batch_size: int = 32
    convert_options: ConvertOptions = field(default_factory=ConvertOptions)

    @property
    def tables(self) -> TableStore:
        return TableStore(self.files)

    @property
    def index_version(self) -> str:
        return compute_index_version(self.chunker.name, self.embedder.name, self.clean_mode)

    # ---------------------------------------------------------------- yükleme
    def ingest(
        self, data: bytes, filename: str, progress: ProgressCallback | None = None
    ) -> DocumentInfo:
        report = progress or _no_progress
        document_id = fingerprint(data)
        existing = self.documents.get(document_id)
        if existing is not None:
            if existing.status == "ready":
                raise DocumentExistsError(detail=f"{existing.filename} ({document_id})")
            # Önceki bir deneme yarıda kalmış (ör. uygulama kapandı): artıkları temizle.
            self._remove_everything(document_id)

        report(0.0, "Dosya okunuyor")
        converting: list[float] = []

        def convert_progress(ratio: float, message: str) -> None:
            converting.append(ratio)
            report(CONVERT_SHARE * ratio, message)

        converted = convert(data, filename, self.convert_options, convert_progress)
        extension = extension_of(filename) or ".pdf"
        pages = clean_pages(converted.pages, self.clean_mode)
        chunks = self.chunker.split([p for p in pages if p.searchable])
        if not chunks:
            detail = f"{filename}: {len(pages)} sayfa, 0 parça"
            raise PdfNoTextError(detail) if converted.kind == "pdf" else DocumentNoTextError(detail)

        self.documents.create(document_id, filename, len(data))
        try:
            self._embed_and_store(
                document_id,
                filename,
                chunks,
                len(pages),
                report,
                start=CONVERT_SHARE if converting else 0.0,
                unit=unit_name(converted.kind),
            )
            self.files.save(document_id, converted.pdf)
            self.files.save_original(document_id, extension, data)
            self.files.save_pages(document_id, converted.pages)
            self.tables.save(document_id, converted.tables)
            self.documents.update(
                document_id,
                status="ready",
                page_count=len(pages),
                chunk_count=len(chunks),
                char_count=sum(c.char_count for c in chunks),
                index_version=self.index_version,
                kind=converted.kind,
                extension=extension,
                ocr_pages=len(converted.ocr_pages),
                notes=list(converted.notes),
            )
            self._record_index_version()
        except BaseException:
            # BaseException: iptal (KeyboardInterrupt) da dahil, her durumda geri al.
            logger.exception("Yükleme başarısız, geri alınıyor: %s (%s)", filename, document_id)
            self._remove_everything(document_id)
            raise

        report(1.0, "Hazır")
        logger.info("Yüklendi: %s (%s), %d parça", filename, document_id, len(chunks))
        info = self.documents.get(document_id)
        assert info is not None
        return info

    def _embed_and_store(
        self,
        document_id: str,
        filename: str,
        chunks: list[Chunk],
        page_count: int,
        report: ProgressCallback,
        start: float = 0.0,
        unit: str = "sayfa",
    ) -> None:
        # F11.3: aynı metinli parçalar (tekrarlanan başlık, alt bilgi, kopya bölüm) bir kez
        # gömülür. Aynı metin her zaman aynı vektörü verir (F11.1: paket düzeni vektörü
        # değiştirmiyor), yani sonuç tek tek gömmeyle birebir aynıdır.
        prepared = [self._embedding_text(filename, chunk) for chunk in chunks]
        unique: dict[str, int] = {}
        for text in prepared:
            unique.setdefault(text, len(unique))
        texts = list(unique)
        vectors: list[list[float]] = []
        last_page = {text: 0 for text in texts}
        for text, chunk in zip(prepared, chunks, strict=True):
            last_page[text] = chunk.page
        for first in range(0, len(texts), self.batch_size):
            batch = texts[first : first + self.batch_size]
            vectors.extend(self.embedder.embed_documents(batch))
            done = first + len(batch)
            # Son %5 vektör yazma, dosya kaydı ve tamamlanma için ayrılır.
            ratio = start + (0.95 - start) * done / len(texts)
            report(ratio, f"{unit} {last_page[batch[-1]]} / {page_count}")
        self.vectors.add(document_id, filename, chunks, [vectors[unique[t]] for t in prepared])

    def _embedding_text(self, filename: str, chunk: Chunk) -> str:
        """Vektöre çevrilecek metin. Başlıklı parçalayıcıda belge ve madde adı öne eklenir;
        `embed_document_prefix="title: "` ile embeddinggemma'nın önerilen biçimi olur:
        "title: <belge | madde> | text: <metin>" (F13.6)."""
        if not self.chunker.uses_titles:
            return chunk.text
        return f"{chunk_title(filename, chunk.heading)} | text: {chunk.text}"

    def _record_index_version(self) -> None:
        """Bütün dokümanlar güncel ayarlarla indekslendiyse kütüphane sürümünü yazar."""
        stale = self.stale_documents()
        if not stale:
            self.meta.set(INDEX_VERSION_KEY, self.index_version)
        else:
            logger.warning(
                "%d doküman eski ayarlarla indekslenmiş (şu anki %s). "
                "Yeniden indeksleme: python -m app.cli reindex",
                len(stale),
                self.index_version,
            )

    def _remove_everything(self, document_id: str) -> None:
        """Dokümanın vektörlerini, dosyasını ve satırını siler; biri başarısız olsa da sürer."""
        steps: list[tuple[str, Callable[[], object]]] = [
            ("vektörler", lambda: self.vectors.delete_document(document_id)),
            ("dosya", lambda: self.files.delete(document_id)),
            ("kayıt", lambda: self.documents.delete(document_id)),
        ]
        for label, step in steps:
            try:
                step()
            except Exception:
                logger.exception("Temizlik adımı başarısız (%s): %s", label, document_id)

    # ---------------------------------------------------------------- sorgular
    def list_documents(self) -> list[DocumentInfo]:
        return self.documents.list(status="ready")

    def get(self, document_id: str) -> DocumentInfo:
        info = self.documents.get(document_id)
        if info is None or info.status != "ready":
            raise DocumentNotFoundError(detail=document_id)
        return info

    def delete(self, document_id: str) -> None:
        if self.documents.get(document_id) is None:
            raise DocumentNotFoundError(detail=document_id)
        self._remove_everything(document_id)
        logger.info("Silindi: %s", document_id)

    def get_chunks(self, document_id: str) -> list[StoredChunk]:
        self.get(document_id)
        return self.vectors.get_document_chunks(document_id)

    def get_pages(self, document_id: str) -> list[Page]:
        """Sayfa metinleri (temizlenmemiş; OCR'lı sayfalarda OCR metni). F10 öncesi yüklenen
        dokümanda saklanan metin yoktur, PDF'ten okunur (v1 ile aynı)."""
        self.get(document_id)
        return self._raw_pages(document_id)

    def _raw_pages(self, document_id: str) -> list[Page]:
        stored = self.files.read_pages(document_id)
        return stored if stored is not None else load_pdf(self.files.read(document_id))

    def stale_documents(self) -> list[DocumentInfo]:
        """Şu anki parçalama/embedding ayarlarından farklı ayarlarla indekslenmiş dokümanlar."""
        return [d for d in self.list_documents() if d.index_version != self.index_version]

    def index_is_current(self) -> bool:
        """Kütüphane şu anki ayarlarla mı indekslendi? Boş kütüphane her zaman günceldir."""
        return not self.stale_documents()

    def reindex(self, progress: ProgressCallback | None = None) -> list[DocumentInfo]:
        """Eski ayarlarla indekslenmiş dokümanları saklanan PDF'lerinden yeniden işler (F2.6).

        Yalnız eskimiş dokümanlara dokunur; bu yüzden yarıda kalırsa (ör. Ollama kapandı)
        komutu yeniden çalıştırmak kaldığı yerden devam eder. Hata olan dokümanın vektörleri
        silinir ve `index_version`'ı boşaltılır (eskimiş sayılır), hata yukarıya iletilir.
        Dönen değer: yeniden işlenen dokümanlar.
        """
        report = progress or _no_progress
        done: list[DocumentInfo] = []
        stale = sorted(self.stale_documents(), key=lambda d: d.created_at)  # yükleme sırası
        for number, doc in enumerate(stale, start=1):
            report((number - 1) / len(stale), f"{doc.filename} ({number} / {len(stale)})")
            pages = clean_pages(self._raw_pages(doc.id), self.clean_mode)
            chunks = self.chunker.split([p for p in pages if p.searchable])
            if not chunks:
                raise PdfNoTextError(detail=f"{doc.filename}: yeni ayarlarla 0 parça")
            self.vectors.delete_document(doc.id)
            try:
                self._embed_and_store(doc.id, doc.filename, chunks, len(pages), _no_progress)
                self.documents.update(
                    doc.id,
                    page_count=len(pages),
                    chunk_count=len(chunks),
                    char_count=sum(c.char_count for c in chunks),
                    index_version=self.index_version,
                )
            except BaseException:
                logger.exception("Yeniden indeksleme başarısız: %s (%s)", doc.filename, doc.id)
                self.vectors.delete_document(doc.id)
                self.documents.update(doc.id, index_version="")
                raise
            logger.info("Yeniden indekslendi: %s, %d parça", doc.filename, len(chunks))
            done.append(self.get(doc.id))
        self._record_index_version()
        report(1.0, "Hazır")
        return done

    def recover_incomplete(self) -> int:
        """Başlangıçta çağrılır: önceki çalışmadan "processing" kalmış dokümanları temizler."""
        stale = [d for d in self.documents.list() if d.status != "ready"]
        for doc in stale:
            logger.warning("Yarım kalmış doküman temizleniyor: %s (%s)", doc.filename, doc.id)
            self._remove_everything(doc.id)
        return len(stale)


def build_ingestion_service(
    settings: Settings,
    embedder: Embedder | None = None,
    sessions: sessionmaker[Session] | None = None,
) -> IngestionService:
    """Ayarlardan servisi kurar.

    `embedder`: testlerde sahte bir embedder vermek için.
    `sessions`: API, bütün servislerin tek bir veritabanı motorunu paylaşması için kendi oturum
    fabrikasını verir (F4.1). Verilmezse (komut satırı, ölçüm betikleri) yeni motor kurulur.
    """
    settings.ensure_dirs()
    if sessions is None:
        engine = create_db_engine(settings.db_path)
        init_db(engine)
        sessions = make_session_factory(engine)
    return IngestionService(
        documents=DocumentRepository(sessions),
        meta=MetaRepository(sessions),
        files=FileStore(settings.documents_dir),
        vectors=VectorStore(settings.chroma_dir, settings.vector_distance),
        embedder=embedder if embedder is not None else build_embedder(settings),
        chunker=build_chunker(settings.chunker, settings.chunk_size, settings.chunk_overlap),
        clean_mode=settings.clean_mode,
        batch_size=settings.ingest_batch_size,
        convert_options=convert_options(settings),
    )


def convert_options(settings: Settings) -> ConvertOptions:
    return ConvertOptions(
        tessdata_dir=settings.tessdata_dir,
        ocr_languages=settings.ocr_languages,
        ocr_dpi=settings.ocr_dpi,
        ocr_min_chars=settings.ocr_min_chars,
        libreoffice_path=settings.libreoffice_path,
        table_max_rows=settings.table_max_rows,
        table_rows_per_page=settings.table_rows_per_page,
        table_preview_rows=settings.table_preview_rows,
    )
