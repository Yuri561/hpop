from datetime import datetime, timezone
import hashlib
import hmac
import json
import time
from types import SimpleNamespace
from typing import Any, BinaryIO, cast
from pathlib import Path
import unittest
from uuid import uuid4

from config.config import settings
from enums.payment_enums import PaymentProviderName, PaymentStatus
from models import Base
from providers.in_process_queue import InProcessQueueProvider
from providers.payment_provider import PaymentVerificationResult
from providers.provider_registry import PaymentProviderRegistry
from providers.queue_provider import JobKind, JobStatus, QueueJob
from schemas.payment_schema import PaymentWebhookRequest
from services.payment_service import PaymentService, PaymentSignatureError
from workers.reconciliation_worker import ReconciliationWorker, compute_backoff_seconds


class FakeJobRepository:
    def __init__(self, jobs: list[SimpleNamespace]):
        self.jobs = jobs
        self.done: list[SimpleNamespace] = []
        self.retried: list[tuple[SimpleNamespace, int, str]] = []
        self.dead_lettered: list[tuple[SimpleNamespace, str]] = []

    def claim_next_due(self):
        for job in self.jobs:
            if job.status == JobStatus.PENDING.value:
                job.status = JobStatus.PROCESSING.value
                job.attempt += 1
                return job
        return None

    def mark_done(self, job):
        job.status = JobStatus.DONE.value
        self.done.append(job)
        return job

    def schedule_retry(self, job, *, delay_seconds: int, error_message: str):
        job.status = JobStatus.PENDING.value
        self.retried.append((job, delay_seconds, error_message))
        return job

    def mark_dead_letter(self, job, *, error_message: str):
        job.status = JobStatus.DEAD_LETTER.value
        self.dead_lettered.append((job, error_message))
        return job


class FakeWebhookEventRepo:
    def __init__(self):
        self.keys: set[str] = set()

    def claim_event(self, *, event_key: str, provider: str, ttl_seconds: int = 300) -> bool:
        _ = (provider, ttl_seconds)
        if event_key in self.keys:
            return False
        self.keys.add(event_key)
        return True


class FakePaymentRepo:
    def __init__(self, record):
        self.record = record

    def get_by_order_id(self, order_id: str):
        return self.record if self.record.order_id == order_id else None

    def get_by_provider_reference(self, provider, ref):
        _ = (provider, ref)
        return None

    def update_status(self, record, *, status, provider_reference=None, paid_at=None):
        record.status = status.value
        record.provider_reference = provider_reference
        record.paid_at = paid_at
        record.updated_at = datetime.now(timezone.utc)
        return record


class FakeMediaRepo:
    def __init__(self, record):
        self.record = record
        self.deleted = False

    def get_by_id(self, application_id, media_id, *, include_deleted=False):
        _ = (application_id, media_id, include_deleted)
        return self.record

    def mark_deleted(self, record):
        record.status = "deleted"
        self.deleted = True
        return record


class FakeMediaStorage:
    def __init__(self):
        self.bucket_name = "hpop-candidate-media-private"
        self.deleted_keys: list[str] = []

    def upload_file(
        self,
        object_key: str,
        file_source: BinaryIO | Path | str,
        *,
        content_type: str,
    ) -> None:
        _ = (object_key, file_source, content_type)

    def delete_object(self, object_key: str) -> None:
        self.deleted_keys.append(object_key)

    def create_signed_urls(
        self,
        object_keys: list[str],
        *,
        expires_in: int,
    ) -> dict[str, str]:
        _ = (object_keys, expires_in)
        return {}


class FakeProvider:
    provider_name = PaymentProviderName.MONCASH

    def __init__(self, *, fail: bool = False):
        self.fail = fail

    def create_payment(self, *, order_id: str, amount_htg: int):
        raise NotImplementedError

    def retrieve_by_transaction_id(self, transaction_id: str):
        if self.fail:
            raise RuntimeError("MonCash temporarily unavailable")
        return PaymentVerificationResult(
            provider=self.provider_name,
            order_id="hpop-order-1",
            provider_reference=transaction_id,
            amount_htg=250,
            currency="HTG",
            status=PaymentStatus.PAID,
        )

    def retrieve_by_order_id(self, order_id: str):
        if self.fail:
            raise RuntimeError("MonCash temporarily unavailable")
        return PaymentVerificationResult(
            provider=self.provider_name,
            order_id=order_id,
            provider_reference="tx-reconciled",
            amount_htg=250,
            currency="HTG",
            status=PaymentStatus.PAID,
        )


class QueueAndWorkerTestCase(unittest.TestCase):
    def test_new_tables_registered_on_metadata(self):
        schema = settings.database_schema
        self.assertIn(f"{schema}.webhook_events", Base.metadata.tables)
        self.assertIn(f"{schema}.background_jobs", Base.metadata.tables)

    def test_in_process_queue_respects_delay(self):
        queue = InProcessQueueProvider()
        immediate = QueueJob(kind=JobKind.RECONCILE_PAYMENT, payload={"order_id": "a"})
        delayed = QueueJob(kind=JobKind.CLEANUP_ORPHAN_MEDIA, payload={"storage_key": "k"})
        queue.enqueue(delayed, delay_seconds=60)
        queue.enqueue(immediate, delay_seconds=0)

        first = queue.dequeue_due()
        self.assertIsNotNone(first)
        assert first is not None
        self.assertEqual(first.payload["order_id"], "a")
        self.assertIsNone(queue.dequeue_due())
        self.assertEqual(len(queue), 1)

    def test_backoff_schedule_grows_and_caps(self):
        self.assertEqual(compute_backoff_seconds(1, jitter=False), 30)
        self.assertEqual(compute_backoff_seconds(2, jitter=False), 120)
        self.assertEqual(compute_backoff_seconds(3, jitter=False), 600)
        self.assertEqual(compute_backoff_seconds(4, jitter=False), 3600)
        self.assertEqual(compute_backoff_seconds(10, jitter=False), 3600)

    def test_worker_reconciles_payment_and_cleans_orphan_media(self):
        now = datetime.now(timezone.utc)
        app_id = uuid4()
        media_id = uuid4()
        payment = SimpleNamespace(
            id=uuid4(),
            application_id=app_id,
            provider="moncash",
            order_id="hpop-order-1",
            provider_reference=None,
            amount=250,
            currency="HTG",
            status="pending",
            redirect_url=None,
            created_at=now,
            updated_at=now,
            paid_at=None,
        )
        media = SimpleNamespace(id=media_id, application_id=app_id, status="pending_upload")
        job_repo = FakeJobRepository(
            [
                SimpleNamespace(
                    id=uuid4(),
                    kind=JobKind.RECONCILE_PAYMENT.value,
                    payload={"order_id": "hpop-order-1", "provider": "moncash"},
                    status="pending",
                    attempt=0,
                    max_attempts=5,
                ),
                SimpleNamespace(
                    id=uuid4(),
                    kind=JobKind.CLEANUP_ORPHAN_MEDIA.value,
                    payload={
                        "application_id": str(app_id),
                        "media_id": str(media_id),
                        "storage_key": "applications/x/photo/y.jpg",
                    },
                    status="pending",
                    attempt=0,
                    max_attempts=5,
                ),
            ]
        )
        registry = PaymentProviderRegistry()
        registry.register(FakeProvider())
        media_repo = FakeMediaRepo(media)
        storage = FakeMediaStorage()

        worker = ReconciliationWorker(
            job_repository=cast(Any, job_repo),
            payment_repository=cast(Any, FakePaymentRepo(payment)),
            provider_registry=registry,
            media_repository=cast(Any, media_repo),
            media_storage=storage,
        )
        self.assertTrue(worker.run_once())
        self.assertTrue(worker.run_once())
        self.assertFalse(worker.run_once())
        self.assertEqual(payment.status, "paid")
        self.assertEqual(payment.provider_reference, "tx-reconciled")
        self.assertEqual(storage.deleted_keys, ["applications/x/photo/y.jpg"])
        self.assertTrue(media_repo.deleted)
        self.assertEqual(len(job_repo.done), 2)

    def test_worker_retries_then_dead_letters(self):
        payment = SimpleNamespace(
            id=uuid4(),
            order_id="hpop-order-1",
            status="pending",
            amount=250,
            currency="HTG",
        )
        retry_job = SimpleNamespace(
            id=uuid4(),
            kind=JobKind.RECONCILE_PAYMENT.value,
            payload={"order_id": "hpop-order-1", "provider": "moncash"},
            status="pending",
            attempt=0,
            max_attempts=2,
        )
        job_repo = FakeJobRepository([retry_job])
        registry = PaymentProviderRegistry()
        registry.register(FakeProvider(fail=True))
        worker = ReconciliationWorker(
            job_repository=cast(Any, job_repo),
            payment_repository=cast(Any, FakePaymentRepo(payment)),
            provider_registry=registry,
            media_repository=cast(Any, FakeMediaRepo(None)),
            media_storage=FakeMediaStorage(),
        )

        worker.run_once()
        self.assertEqual(len(job_repo.retried), 1)
        self.assertEqual(len(job_repo.dead_lettered), 0)

        worker.run_once()
        self.assertEqual(len(job_repo.dead_lettered), 1)
        self.assertEqual(retry_job.status, JobStatus.DEAD_LETTER.value)

    def test_webhook_replay_store_blocks_duplicate_signed_payload(self):
        now = datetime.now(timezone.utc)
        payment = SimpleNamespace(
            id=uuid4(),
            application_id=uuid4(),
            provider="moncash",
            order_id="hpop-order-1",
            provider_reference=None,
            amount=250,
            currency="HTG",
            status="pending",
            redirect_url=None,
            created_at=now,
            updated_at=now,
            paid_at=None,
        )
        secret = "whsec-replay-test"
        registry = PaymentProviderRegistry()
        registry.register(FakeProvider(), webhook_secret=secret)
        service = PaymentService(
            repository=cast(Any, FakePaymentRepo(payment)),
            application_repository=cast(Any, None),
            provider_registry=registry,
            webhook_event_repository=cast(Any, FakeWebhookEventRepo()),
        )
        ts = str(int(time.time()))
        raw = json.dumps({"transactionId": "tx-replay-1", "orderId": "hpop-order-1"}).encode()
        sig = hmac.new(secret.encode(), f"{ts}.".encode() + raw, hashlib.sha256).hexdigest()
        payload = PaymentWebhookRequest(transaction_id="tx-replay-1", order_id="hpop-order-1")

        first = service.verify_and_record_webhook(
            payload, raw_body=raw, signature_header=sig, timestamp_header=ts
        )
        self.assertEqual(first.status, PaymentStatus.PAID)

        with self.assertRaises(PaymentSignatureError):
            service.verify_and_record_webhook(
                payload, raw_body=raw, signature_header=sig, timestamp_header=ts
            )

    def test_payment_service_enqueues_reconciliation_on_provider_error(self):
        from providers.payment_provider import PaymentProviderError

        class FailingProvider(FakeProvider):
            def retrieve_by_transaction_id(self, transaction_id: str):
                raise PaymentProviderError("Temporary provider timeout")

        enqueued: list[tuple[JobKind, dict[str, str]]] = []

        class RecordingJobRepo:
            def enqueue(self, *, kind: JobKind, payload: dict[str, str], **_kwargs):
                enqueued.append((kind, payload))

        now = datetime.now(timezone.utc)
        payment = SimpleNamespace(
            id=uuid4(),
            application_id=uuid4(),
            provider="moncash",
            order_id="hpop-order-timeout",
            provider_reference=None,
            amount=250,
            currency="HTG",
            status="pending",
            redirect_url=None,
            created_at=now,
            updated_at=now,
            paid_at=None,
        )
        registry = PaymentProviderRegistry()
        registry.register(FailingProvider())
        service = PaymentService(
            repository=cast(Any, FakePaymentRepo(payment)),
            application_repository=cast(Any, None),
            provider_registry=registry,
            job_repository=cast(Any, RecordingJobRepo()),
        )
        payload = PaymentWebhookRequest(transaction_id="tx-timeout", order_id="hpop-order-timeout")
        with self.assertRaises(PaymentProviderError):
            service.verify_and_record_webhook(payload)

        self.assertEqual(len(enqueued), 1)
        self.assertEqual(enqueued[0][0], JobKind.RECONCILE_PAYMENT)
        self.assertEqual(enqueued[0][1]["order_id"], "hpop-order-timeout")
        self.assertEqual(enqueued[0][1]["transaction_id"], "tx-timeout")

    def test_media_service_enqueues_orphan_cleanup_on_delete_failure(self):
        from services.media_service import MediaService, MediaStorageError

        enqueued: list[tuple[JobKind, dict[str, str]]] = []

        class RecordingJobRepo:
            def enqueue(self, *, kind: JobKind, payload: dict[str, str], **_kwargs):
                enqueued.append((kind, payload))

        class FailingDeleteStorage(FakeMediaStorage):
            def delete_object(self, object_key: str) -> None:
                raise RuntimeError("Transient storage error")

        app_id = uuid4()
        media_id = uuid4()
        record = SimpleNamespace(
            id=media_id,
            application_id=app_id,
            storage_key=f"applications/{app_id}/photo/{media_id}.jpg",
            size_bytes=1234,
            status="ready",
        )
        service = MediaService(
            repository=cast(Any, FakeMediaRepo(record)),
            storage=FailingDeleteStorage(),
            max_photo_bytes=1024 * 1024,
            max_video_bytes=1024 * 1024,
            signed_url_ttl_seconds=120,
            job_repository=cast(Any, RecordingJobRepo()),
        )
        with self.assertRaises(MediaStorageError):
            service.delete_media(app_id, media_id)

        self.assertEqual(len(enqueued), 1)
        self.assertEqual(enqueued[0][0], JobKind.CLEANUP_ORPHAN_MEDIA)
        self.assertEqual(enqueued[0][1]["storage_key"], record.storage_key)
