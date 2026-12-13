"""Doküman deposu (F1.4).

Kütüphane listesi artık bu tablodan gelir. v1'de her tıklamada Chroma'daki BÜTÜN parçaların
etiketleri çekilip liste oradan çıkarılıyordu (PLAN A2).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.storage.models import Document


@dataclass(frozen=True)
class DocumentInfo:
    id: str
    filename: str
    size_bytes: int
    page_count: int
    chunk_count: int
    char_count: int
    status: str
    index_version: str
    created_at: datetime
    kind: str = "pdf"  # F10.3: pdf | image | docx | pptx | xlsx | csv | text | markdown | html
    extension: str = ".pdf"
    ocr_pages: int = 0
    notes: tuple[str, ...] = ()


def _to_info(row: Document) -> DocumentInfo:
    return DocumentInfo(
        id=row.id,
        filename=row.filename,
        size_bytes=row.size_bytes,
        page_count=row.page_count,
        chunk_count=row.chunk_count,
        char_count=row.char_count,
        status=row.status,
        index_version=row.index_version,
        created_at=row.created_at,
        kind=row.kind or "pdf",
        extension=row.extension or ".pdf",
        ocr_pages=row.ocr_pages or 0,
        notes=tuple(row.notes or ()),
    )


class DocumentRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    def get(self, document_id: str) -> DocumentInfo | None:
        with self._sessions() as session:
            row = session.get(Document, document_id)
            return _to_info(row) if row else None

    def exists(self, document_id: str) -> bool:
        return self.get(document_id) is not None

    def list(self, status: str | None = None) -> list[DocumentInfo]:
        """En yeni en üstte."""
        query = select(Document).order_by(Document.created_at.desc())
        if status is not None:
            query = query.where(Document.status == status)
        with self._sessions() as session:
            return [_to_info(row) for row in session.scalars(query)]

    def create(self, document_id: str, filename: str, size_bytes: int) -> DocumentInfo:
        with self._sessions() as session, session.begin():
            row = Document(
                id=document_id, filename=filename, size_bytes=size_bytes, status="processing"
            )
            session.add(row)
        return _to_info(row)

    def update(self, document_id: str, **fields: Any) -> None:
        with self._sessions() as session, session.begin():
            row = session.get(Document, document_id)
            if row is None:
                return
            for name, value in fields.items():
                setattr(row, name, value)

    def delete(self, document_id: str) -> bool:
        with self._sessions() as session, session.begin():
            row = session.get(Document, document_id)
            if row is None:
                return False
            session.delete(row)
            return True
