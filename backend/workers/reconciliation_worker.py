from datetime import datetime, timezone
import logging
import random
from uuid import UUID

from enums.payment_enums import (
    ALLOWED_STATUS_TRANSITIONS,
    PaymentProviderName,
    PaymentStatus,
)
from providers.provider_registry import PaymentProviderRegistry
from providers.queue_provider import JobKind
from repositories.job_repository import BackgroundJobRepository
from repositories.media_repository import MediaRepository
from repositories.payment_repository import PaymentRepository
from services.media_storage import MediaStorageProtocol

logger = logging.getLogger(__name__)

_BACKOFF_SCHEDULE_SECONDS = (30, 120, 600, 3600)


def compute_backoff_seconds(attempt: int, *, jitter: bool = True) -> int:
    """Compute bounded exponential backoff (30s → 2m → 10m → 1h) with optional jitter."""
    idx = max(0, min(attempt - 1, len(_BACKOFF_SCHEDULE_SECONDS) - 1))
    base = _BACKOFF_SCHEDULE_SECONDS[idx]
    if not jitter:
        return base
    return round(base * random.uniform(0.8, 1.2))


class ReconciliationWorker:
    """Idempotent worker executing queued payment reconciliation and orphan cleanup jobs."""

    def __init__(
        self,
        *,
        job_repository: BackgroundJobRepository,
        payment_repository: PaymentRepository,
        provider_registry: PaymentProviderRegistry,
        media_repository: MediaRepository,
        media_storage: MediaStorageProtocol,
    ) -> None:
        self.job_repository = job_repository
        self.payment_repository = payment_repository
        self.provider_registry = provider_registry
        self.media_repository = media_repository
        self.media_storage = media_storage

    def run_once(self) -> bool:
        """Claim and process a single due job. Returns ``False`` when queue is empty."""
        job = self.job_repository.claim_next_due()
        if job is None:
            return False

        try:
            kind = JobKind(job.kind)
            if kind is JobKind.RECONCILE_PAYMENT:
                self._handle_reconcile_payment(job.payload)
            elif kind is JobKind.CLEANUP_ORPHAN_MEDIA:
                self._handle_cleanup_orphan_media(job.payload)
            else:
                raise ValueError(f"Unsupported job kind: {job.kind}")
        except Exception as exc:
            error_msg = f"{type(exc).__name__}: {exc}"
            if job.attempt >= job.max_attempts:
                self.job_repository.mark_dead_letter(job, error_message=error_msg)
                logger.error(
                    "worker_job_dead_letter job_id=%s kind=%s attempt=%d",
                    job.id,
                    job.kind,
                    job.attempt,
                )
            else:
                delay = compute_backoff_seconds(job.attempt)
                self.job_repository.schedule_retry(
                    job,
                    delay_seconds=delay,
                    error_message=error_msg,
                )
                logger.warning(
                    "worker_job_retry_scheduled job_id=%s kind=%s attempt=%d delay_s=%d",
                    job.id,
                    job.kind,
                    job.attempt,
                    delay,
                )
            return True

        self.job_repository.mark_done(job)
        logger.info(
            "worker_job_done job_id=%s kind=%s attempt=%d",
            job.id,
            job.kind,
            job.attempt,
        )
        return True

    def _handle_reconcile_payment(self, payload: dict[str, str]) -> None:
        order_id = payload["order_id"]
        provider_name = PaymentProviderName(payload["provider"])
        record = self.payment_repository.get_by_order_id(order_id)
        if record is None:
            logger.info("reconcile_payment_skipped_missing order_id=%s", order_id)
            return

        current_status = PaymentStatus(record.status)
        if current_status in {PaymentStatus.PAID, PaymentStatus.REFUNDED}:
            return

        adapter = self.provider_registry.get_adapter(provider_name)
        tx_id = payload.get("transaction_id")
        if tx_id:
            verification = adapter.retrieve_by_transaction_id(tx_id)
        else:
            verification = adapter.retrieve_by_order_id(order_id)

        if verification.currency != record.currency or (
            verification.amount_htg is not None and verification.amount_htg != record.amount
        ):
            raise ValueError("Provider-verified amount/currency mismatch during reconciliation.")

        target_status = verification.status
        if target_status == current_status:
            return
        if target_status not in ALLOWED_STATUS_TRANSITIONS.get(current_status, frozenset()):
            raise ValueError(
                f"Invalid transition {current_status.value} -> {target_status.value}"
            )

        paid_at = datetime.now(timezone.utc) if target_status == PaymentStatus.PAID else None
        self.payment_repository.update_status(
            record,
            status=target_status,
            provider_reference=verification.provider_reference,
            paid_at=paid_at,
        )

    def _handle_cleanup_orphan_media(self, payload: dict[str, str]) -> None:
        storage_key = payload["storage_key"]
        self.media_storage.delete_object(storage_key)

        application_id_raw = payload.get("application_id")
        media_id_raw = payload.get("media_id")
        if application_id_raw and media_id_raw:
            record = self.media_repository.get_by_id(
                UUID(application_id_raw),
                UUID(media_id_raw),
                include_deleted=True,
            )
            if record is not None:
                self.media_repository.mark_deleted(record)
