from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.engine import CursorResult
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models.background_job import BackgroundJob
from models.webhook_event import WebhookEvent
from providers.queue_provider import JobKind, JobStatus


class WebhookEventRepository:
    """Durable replay-deduplication store backed by ``hpop.webhook_events``."""

    def __init__(self, db: Session):
        self.db = db

    def claim_event(
        self,
        *,
        event_key: str,
        provider: str,
        ttl_seconds: int = 300,
    ) -> bool:
        """Atomically claim ``event_key``. Returns ``False`` if it was already processed."""
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=max(1, ttl_seconds))
        record = WebhookEvent(
            event_key=event_key,
            provider=provider,
            expires_at=expires_at,
        )
        self.db.add(record)
        try:
            self.db.commit()
            return True
        except IntegrityError:
            self.db.rollback()
            return False

    def purge_expired(self, *, now: datetime | None = None) -> int:
        cutoff = now or datetime.now(timezone.utc)
        stmt = delete(WebhookEvent).where(WebhookEvent.expires_at < cutoff)
        result: CursorResult = self.db.execute(stmt)  # type: ignore[assignment]
        self.db.commit()
        # pyrefly: ignore[unnecessary-type-conversion]
        return int(result.rowcount or 0)


class BackgroundJobRepository:
    """Transactional outbox repository backed by ``hpop.background_jobs``."""

    def __init__(self, db: Session):
        self.db = db

    def enqueue(
        self,
        *,
        kind: JobKind,
        payload: dict[str, str],
        delay_seconds: int = 0,
        max_attempts: int = 5,
    ) -> BackgroundJob:
        run_after = datetime.now(timezone.utc) + timedelta(seconds=max(0, delay_seconds))
        job = BackgroundJob(
            kind=kind.value,
            payload=payload,
            status=JobStatus.PENDING.value,
            attempt=0,
            max_attempts=max_attempts,
            run_after=run_after,
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def claim_next_due(self, *, now: datetime | None = None) -> BackgroundJob | None:
        cutoff = now or datetime.now(timezone.utc)
        stmt = (
            select(BackgroundJob)
            .where(
                BackgroundJob.status == JobStatus.PENDING.value,
                BackgroundJob.run_after <= cutoff,
            )
            .order_by(BackgroundJob.run_after.asc())
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        job = self.db.execute(stmt).scalar_one_or_none()
        if job is None:
            return None
        job.status = JobStatus.PROCESSING.value
        job.attempt += 1
        job.updated_at = cutoff
        self.db.commit()
        self.db.refresh(job)
        return job

    def mark_done(self, job: BackgroundJob) -> BackgroundJob:
        job.status = JobStatus.DONE.value
        job.last_error = None
        job.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(job)
        return job

    def schedule_retry(
        self,
        job: BackgroundJob,
        *,
        delay_seconds: int,
        error_message: str,
    ) -> BackgroundJob:
        now = datetime.now(timezone.utc)
        job.status = JobStatus.PENDING.value
        job.run_after = now + timedelta(seconds=max(1, delay_seconds))
        job.last_error = error_message[:500]
        job.updated_at = now
        self.db.commit()
        self.db.refresh(job)
        return job

    def mark_dead_letter(self, job: BackgroundJob, *, error_message: str) -> BackgroundJob:
        job.status = JobStatus.DEAD_LETTER.value
        job.last_error = error_message[:500]
        job.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(job)
        return job

    def get_by_id(self, job_id: UUID) -> BackgroundJob | None:
        return self.db.get(BackgroundJob, job_id)
