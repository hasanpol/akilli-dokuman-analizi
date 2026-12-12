"""Yükleme işi şemaları ve ilerleme akışının olayları."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.api.schemas.documents import DocumentOut
from app.storage.repositories.jobs import JobInfo


class JobOut(BaseModel):
    id: str
    document_id: str | None = Field(description="Parmak izi (dosya okunabildiyse)")
    filename: str
    status: Literal["queued", "running", "done", "failed"]
    progress: float = Field(ge=0.0, le=1.0)
    message: str = Field(description="ör. 'sayfa 12 / 112' ya da Türkçe hata mesajı")
    error_code: str = Field(description="Başarısızsa hata kodu, ör. PDF_ENCRYPTED")
    created_at: datetime
    finished_at: datetime | None

    @classmethod
    def of(cls, info: JobInfo) -> "JobOut":
        return cls(
            id=info.id,
            document_id=info.document_id,
            filename=info.filename,
            status=info.status,  # type: ignore[arg-type]
            progress=info.progress,
            message=info.message,
            error_code=info.error_code,
            created_at=info.created_at,
            finished_at=info.finished_at,
        )


class JobProgressEventData(BaseModel):
    type: Literal["progress"] = "progress"
    job: JobOut


class JobDoneEventData(BaseModel):
    type: Literal["done"] = "done"
    job: JobOut
    document: DocumentOut


class JobFailedEventData(BaseModel):
    type: Literal["failed"] = "failed"
    job: JobOut
    code: str
    message: str


JOB_EVENT_MODELS: tuple[type[BaseModel], ...] = (
    JobProgressEventData,
    JobDoneEventData,
    JobFailedEventData,
)
