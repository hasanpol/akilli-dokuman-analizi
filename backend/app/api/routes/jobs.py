"""Yükleme işleri: durum ve ilerleme akışı (SSE)."""

import asyncio
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from app.api.deps import ServicesDep
from app.api.openapi import event_stream_doc
from app.api.schemas.common import ERROR_RESPONSES
from app.api.schemas.documents import DocumentOut
from app.api.schemas.jobs import (
    JOB_EVENT_MODELS,
    JobDoneEventData,
    JobFailedEventData,
    JobOut,
    JobProgressEventData,
)
from app.api.sse import KEEPALIVE, EventStreamResponse, format_event
from app.services.container import Services

router = APIRouter(prefix="/jobs", tags=["yükleme işleri"], responses=ERROR_RESPONSES)

POLL_SECONDS = 0.2
KEEPALIVE_SECONDS = 15.0


@router.get("", response_model=list[JobOut])
def list_jobs(services: ServicesDep) -> list[JobOut]:
    """Son 50 iş, en yeni en üstte (sayfa yenilenince süren yüklemeleri bulmak için)."""
    return [JobOut.of(j) for j in services.jobs.jobs.recent()]


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: str, services: ServicesDep) -> JobOut:
    return JobOut.of(services.jobs.jobs.get(job_id))


def _final_event(services: Services, job: JobOut) -> BaseModel:
    if job.status == "done" and job.document_id is not None:
        info = services.ingestion.get(job.document_id)
        document = DocumentOut.of(info, services.ingestion.index_version)
        return JobDoneEventData(job=job, document=document)
    return JobFailedEventData(job=job, code=job.error_code, message=job.message)


async def job_events(services: Services, job_id: str) -> AsyncIterator[str]:
    """İşin durumuna kısa aralıklarla bakar; değiştikçe `progress`, sonunda `done`/`failed`.

    Yoklama (polling) bilerek seçildi: iş durumu zaten veritabanında, en basit ve anlatılabilir
    yol. 0,2 sn aralık arayüzde akıcı görünür, veritabanına yük değildir.
    """
    last: tuple[Any, ...] | None = None
    quiet = 0.0
    while True:
        job = JobOut.of(await run_in_threadpool(services.jobs.jobs.get, job_id))
        if job.status in ("done", "failed"):
            yield format_event(await run_in_threadpool(_final_event, services, job))
            return
        state = (job.status, job.progress, job.message)
        if state != last:
            yield format_event(JobProgressEventData(job=job))
            last, quiet = state, 0.0
        elif quiet >= KEEPALIVE_SECONDS:
            yield KEEPALIVE
            quiet = 0.0
        await asyncio.sleep(POLL_SECONDS)
        quiet += POLL_SECONDS


_JOB_STREAM_DOC = event_stream_doc("Olay akışı: progress… → done (ya da failed)", JOB_EVENT_MODELS)


@router.get("/{job_id}/events", response_class=EventStreamResponse, responses=_JOB_STREAM_DOC)
def job_event_stream(job_id: str, services: ServicesDep) -> EventStreamResponse:
    """Yükleme ilerlemesi (SSE). İş zaten bittiyse tek bir done/failed olayı gelir."""
    services.jobs.jobs.get(job_id)  # yoksa 404 JSON
    return EventStreamResponse(job_events(services, job_id))
