"""Doküman analizi deposu (F10.6)."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, sessionmaker

from app.storage.models import DocumentAnalysis, utc_now


@dataclass(frozen=True)
class AnalysisInfo:
    document_id: str
    model_id: str
    content: str
    prompt_version: str
    created_at: datetime
    metrics: dict[str, Any] = field(default_factory=dict)


def _to_info(row: DocumentAnalysis) -> AnalysisInfo:
    return AnalysisInfo(
        document_id=row.document_id,
        model_id=row.model_id,
        content=row.content,
        prompt_version=row.prompt_version,
        created_at=row.created_at,
        metrics=dict(row.metrics or {}),
    )


class AnalysisRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    def get(self, document_id: str, model_id: str | None = None) -> AnalysisInfo | None:
        """Model verilmezse dokümanın en yeni analizi."""
        query = select(DocumentAnalysis).where(DocumentAnalysis.document_id == document_id)
        if model_id is not None:
            query = query.where(DocumentAnalysis.model_id == model_id)
        query = query.order_by(DocumentAnalysis.created_at.desc())
        with self._sessions() as session:
            row = session.scalars(query).first()
            return _to_info(row) if row else None

    def save(
        self,
        document_id: str,
        model_id: str,
        content: str,
        prompt_version: str,
        metrics: dict[str, Any],
    ) -> AnalysisInfo:
        with self._sessions() as session, session.begin():
            row = session.get(DocumentAnalysis, (document_id, model_id))
            if row is None:
                row = DocumentAnalysis(document_id=document_id, model_id=model_id)
                session.add(row)
            row.content = content
            row.prompt_version = prompt_version
            row.metrics = metrics
            row.created_at = utc_now()
        return _to_info(row)

    def delete_document(self, document_id: str) -> None:
        with self._sessions() as session, session.begin():
            session.execute(
                delete(DocumentAnalysis).where(DocumentAnalysis.document_id == document_id)
            )
