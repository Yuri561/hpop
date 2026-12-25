from collections import deque
from dataclasses import dataclass
import threading
import time

from providers.queue_provider import QueueJob


@dataclass(frozen=True)
class _ScheduledJob:
    run_at: float
    job: QueueJob


class InProcessQueueProvider:
    """Zero-infra thread-safe queue adapter for local dev and isolated unit tests."""

    def __init__(self, *, max_size: int = 10_000) -> None:
        self._lock = threading.Lock()
        self._max_size = max_size
        self._items: deque[_ScheduledJob] = deque()

    def enqueue(self, job: QueueJob, *, delay_seconds: int = 0) -> None:
        run_at = time.monotonic() + max(0, delay_seconds)
        with self._lock:
            if len(self._items) >= self._max_size:
                raise RuntimeError("In-process queue capacity exceeded.")
            self._items.append(_ScheduledJob(run_at=run_at, job=job))

    def dequeue_due(self, *, now: float | None = None) -> QueueJob | None:
        current = time.monotonic() if now is None else now
        with self._lock:
            for idx, entry in enumerate(self._items):
                if entry.run_at <= current:
                    del self._items[idx]
                    return entry.job
        return None

    def __len__(self) -> int:
        with self._lock:
            return len(self._items)
