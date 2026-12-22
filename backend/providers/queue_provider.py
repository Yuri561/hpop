from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol
from uuid import UUID, uuid4


class JobKind(str, Enum):
    RECONCILE_PAYMENT = "reconcile_payment"
    CLEANUP_ORPHAN_MEDIA = "cleanup_orphan_media"


class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    DONE = "done"
    DEAD_LETTER = "dead_letter"


@dataclass(frozen=True)
class QueueJob:
    """Opaque ID-only job message — never put secrets, tokens, or PII in ``payload``."""

    kind: JobKind
    payload: dict[str, str]
    job_id: UUID = field(default_factory=uuid4)
    attempt: int = 0
    max_attempts: int = 5


class QueueProviderProtocol(Protocol):
    """Minimal queue adapter contract (swap in-process for Redis/ARQ without router changes)."""

    def enqueue(self, job: QueueJob, *, delay_seconds: int = 0) -> None:
        ...
