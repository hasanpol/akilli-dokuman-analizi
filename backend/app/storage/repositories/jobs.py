"""Yükleme işi deposu (F4.3): her PDF yüklemesi bir iş satırıdır (sıra, ilerleme, sonuç)."""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import CursorResult, delete, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import JobNotFoundError
from app.storage.models import IngestionJob, utc_now

FINISHED = ("done", "failed")


@dataclass(frozen=True)
class JobInfo:
    id: str
    document_id: str | None
    filename: str
    status: str  # queued | running | done | failed
    progress: float  # 0..1
    message: str
    error_code: str
    created_at: datetime
    finished_at: datetime | None

    @property
    def finished(self) -> bool:
        return self.status in FINISHED


def _to_info(row: IngestionJob) -> JobInfo:
    return JobInfo(
        id=row.id,
        document_id=row.document_id,
        filename=row.filename,
        status=row.status,
        progress=row.progress,
        message=row.message,
        error_code=row.error_code,
        created_at=row.created_at,
        finished_at=row.finished_at,
    )


class JobRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    def create(self, filename: str, document_id: str | None = None, **fields: Any) -> JobInfo:
        row = IngestionJob(
            id=uuid.uuid4().hex,
            filename=filename,
            document_id=document_id,
            status=fields.pop("status", "queued"),
            progress=0.0,
            message=fields.pop("message", "Sırada"),
            **fields,
        )
        with self._sessions() as session, session.begin():
            session.add(row)
        return _to_info(row)

    def get(self, job_id: str) -> JobInfo:
        with self._sessions() as session:
            row = session.get(IngestionJob, job_id)
            if row is None:
                raise JobNotFoundError(detail=job_id)
            return _to_info(row)

    def recent(self, limit: int = 50) -> list[JobInfo]:
        """En yeni en üstte."""
        query = select(IngestionJob).order_by(IngestionJob.created_at.desc()).limit(limit)
        with self._sessions() as session:
            return [_to_info(row) for row in session.scalars(query)]

    def update(self, job_id: str, **fields: Any) -> None:
        with self._sessions() as session, session.begin():
            row = session.get(IngestionJob, job_id)
            if row is None:
                return
            for name, value in fields.items():
                setattr(row, name, value)
            if fields.get("status") in FINISHED:
                row.finished_at = utc_now()

    def delete_finished_for_document(self, document_id: str) -> int:
        """Doküman silinince ona ait bitmiş işler de gider: "Hazır" kartı silinen dokümanı
        anmasın. Süren işlere dokunulmaz (işçi onları kendisi bitirir)."""
        query = delete(IngestionJob).where(
            IngestionJob.document_id == document_id, IngestionJob.status.in_(FINISHED)
        )
        with self._sessions() as session, session.begin():
            result: CursorResult[Any] = session.execute(query)  # type: ignore[assignment]
            return result.rowcount

    def fail_unfinished(self, message: str, error_code: str) -> int:
        """Açılışta: önceki çalışmadan sırada ya da yarıda kalmış işleri başarısız sayar."""
        with self._sessions() as session, session.begin():
            rows = list(
                session.scalars(
                    select(IngestionJob).where(IngestionJob.status.in_(("queued", "running")))
                )
            )
            for row in rows:
                row.status = "failed"
                row.message = message
                row.error_code = error_code
                row.finished_at = utc_now()
            return len(rows)
