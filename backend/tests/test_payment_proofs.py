from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any, BinaryIO, cast
import unittest
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from config.config import settings
from dependencies.media_dependencies import (
    AuthPrincipal,
    get_application_repository,
    get_current_principal,
)
from dependencies.payment_proof_dependencies import get_payment_proof_service
from enums.payment_enums import PaymentProofStatus, PaymentProviderName, PaymentStatus
from main import app
from models import Base
from services.payment_proof_service import (
    PaymentProofService,
    mask_transaction_reference,
    normalize_transaction_reference,
)

PNG_BYTES = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + b"\x00" * 64


class FakeApplicationRepo:
    def __init__(self, ownership: dict[UUID, UUID]):
        self.ownership = ownership

    def is_owned_by(self, application_id: UUID, owner_id: UUID) -> bool:
        return self.ownership.get(application_id) == owner_id


class FakePaymentRepo:
    def __init__(self, payments: dict[UUID, SimpleNamespace]):
        self.payments = payments

    def get_by_id(self, payment_id: UUID):
        return self.payments.get(payment_id)

    def update_status(self, record, *, status, provider_reference=None, paid_at=None):
        record.status = status.value
        if provider_reference is not None:
            record.provider_reference = provider_reference
        if paid_at is not None:
            record.paid_at = paid_at
        record.updated_at = datetime.now(timezone.utc)
        return record


class FakeProofRepo:
    def __init__(self):
        self.proofs: dict[UUID, SimpleNamespace] = {}
        self.unique_refs: set[tuple[str, str]] = set()

    def create(
        self,
        *,
        proof_id: UUID,
        payment_id: UUID,
        application_id: UUID,
        provider: PaymentProviderName,
        submitted_by: UUID,
        transaction_reference: str,
        bucket_name: str,
        storage_key: str,
        content_type: str,
        size_bytes: int,
        sha256_checksum: str,
    ):
        key = (provider.value, transaction_reference)
        if key in self.unique_refs:
            raise IntegrityError("INSERT", {}, Exception("duplicate provider_ref"))
        self.unique_refs.add(key)
        now = datetime.now(timezone.utc)
        rec = SimpleNamespace(
            id=proof_id,
            payment_id=payment_id,
            application_id=application_id,
            provider=provider.value,
            submitted_by=submitted_by,
            transaction_reference=transaction_reference,
            bucket_name=bucket_name,
            storage_key=storage_key,
            content_type=content_type,
            size_bytes=size_bytes,
            sha256_checksum=sha256_checksum,
            status=PaymentProofStatus.PENDING_REVIEW.value,
            reviewed_by=None,
            reviewed_at=None,
            rejection_reason=None,
            created_at=now,
            updated_at=now,
        )
        self.proofs[proof_id] = rec
        return rec

    def get_by_id(self, proof_id: UUID):
        return self.proofs.get(proof_id)

    def get_latest_by_payment(self, application_id: UUID, payment_id: UUID):
        matched = [
            p
            for p in self.proofs.values()
            if p.application_id == application_id and p.payment_id == payment_id
        ]
        if not matched:
            return None
        matched.sort(key=lambda r: r.created_at, reverse=True)
        return matched[0]

    def list_by_status(self, *, status=PaymentProofStatus.PENDING_REVIEW, limit=50, offset=0):
        matched = [
            p
            for p in self.proofs.values()
            if status is None or p.status == status.value
        ]
        matched.sort(key=lambda r: r.created_at, reverse=True)
        return matched[offset : offset + limit], len(matched)

    def record_review(self, record, *, status, reviewed_by, rejection_reason=None):
        now = datetime.now(timezone.utc)
        record.status = status.value
        record.reviewed_by = reviewed_by
        record.reviewed_at = now
        record.rejection_reason = rejection_reason
        record.updated_at = now
        return record


class FakeReceiptStorage:
    def __init__(self):
        self.bucket_name = "hpop-payment-proofs-private"
        self.objects: dict[str, bytes] = {}
        self.deleted_keys: list[str] = []

    def upload_file(
        self,
        object_key: str,
        file_source: BinaryIO | Path | str,
        *,
        content_type: str,
    ) -> None:
        _ = content_type
        if isinstance(file_source, (str, Path)):
            self.objects[object_key] = Path(file_source).read_bytes()
        else:
            file_source.seek(0)
            self.objects[object_key] = file_source.read()

    def delete_object(self, object_key: str) -> None:
        self.deleted_keys.append(object_key)
        self.objects.pop(object_key, None)

    def create_signed_urls(
        self, object_keys: list[str], *, expires_in: int
    ) -> dict[str, str]:
        return {
            key: f"https://receipts.example.local/{key}?exp={expires_in}"
            for key in object_keys
            if key in self.objects
        }


class PaymentProofTestCase(unittest.TestCase):
    def setUp(self):
        self.owner_id = uuid4()
        self.staff_id = uuid4()
        self.app_id = uuid4()
        self.other_app_id = uuid4()
        self.payment_id = uuid4()
        now = datetime.now(timezone.utc)
        self.payment = SimpleNamespace(
            id=self.payment_id,
            application_id=self.app_id,
            provider="natcash",
            order_id="hpop-nc-1",
            provider_reference=None,
            amount=250,
            currency="HTG",
            status="pending",
            redirect_url=None,
            created_at=now,
            updated_at=now,
            paid_at=None,
        )
        self.proof_repo = FakeProofRepo()
        self.payment_repo = FakePaymentRepo({self.payment_id: self.payment})
        self.storage = FakeReceiptStorage()
        self.service = PaymentProofService(
            proof_repository=cast(Any, self.proof_repo),
            payment_repository=cast(Any, self.payment_repo),
            storage=self.storage,
            max_receipt_bytes=2048,
            signed_url_ttl_seconds=120,
        )
        self.owner_principal = AuthPrincipal(user_id=self.owner_id, role="candidate")
        self.staff_principal = AuthPrincipal(user_id=self.staff_id, role="staff")
        app.dependency_overrides[get_current_principal] = lambda: self.owner_principal
        app.dependency_overrides[get_application_repository] = lambda: FakeApplicationRepo(
            {self.app_id: self.owner_id, self.other_app_id: uuid4()}
        )
        app.dependency_overrides[get_payment_proof_service] = lambda: self.service
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()

    def test_payment_proofs_table_registered(self):
        self.assertIn(f"{settings.database_schema}.payment_proofs", Base.metadata.tables)

    def test_reference_normalize_and_mask(self):
        self.assertEqual(normalize_transaction_reference(" nc 1234-abcd "), "NC1234-ABCD")
        self.assertEqual(mask_transaction_reference("NC1234-ABCD"), "****ABCD")
        self.assertEqual(mask_transaction_reference("1234"), "****")

    def test_candidate_gets_masked_card_and_payment_stays_pending(self):
        resp = self.client.post(
            f"/api/v1/applications/{self.app_id}/payments/{self.payment_id}/proof",
            data={"transaction_reference": "nc-99887766"},
            files={"file": ("receipt.png", PNG_BYTES, "image/png")},
        )
        self.assertEqual(resp.status_code, 201)
        body = resp.json()
        self.assertEqual(body["status"], "pending_review")
        self.assertEqual(body["masked_reference"], "****7766")
        self.assertNotIn("signed_url", body)
        self.assertNotIn("storage_key", body)
        self.assertEqual(self.payment.status, "pending")  # Never auto-settles.

        card = self.client.get(
            f"/api/v1/applications/{self.app_id}/payments/{self.payment_id}/proof"
        )
        self.assertEqual(card.status_code, 200)
        self.assertEqual(card.headers.get("cache-control"), "no-store")
        self.assertEqual(card.json()["masked_reference"], "****7766")

    def test_non_owner_and_non_staff_are_forbidden(self):
        non_owner = self.client.post(
            f"/api/v1/applications/{self.other_app_id}/payments/{self.payment_id}/proof",
            data={"transaction_reference": "nc-11112222"},
            files={"file": ("receipt.png", PNG_BYTES, "image/png")},
        )
        self.assertEqual(non_owner.status_code, 403)

        queue_resp = self.client.get("/api/v1/payments/proofs/review-queue")
        self.assertEqual(queue_resp.status_code, 403)

        verify_resp = self.client.post(
            f"/api/v1/payments/{self.payment_id}/proof/{uuid4()}/verify",
            json={"decision": "approve"},
        )
        self.assertEqual(verify_resp.status_code, 403)

    def test_rejects_spoofed_magic_bytes_and_oversize(self):
        bad_mime = self.client.post(
            f"/api/v1/applications/{self.app_id}/payments/{self.payment_id}/proof",
            data={"transaction_reference": "nc-badtype"},
            files={"file": ("fake.png", b"not an image", "image/png")},
        )
        self.assertEqual(bad_mime.status_code, 415)

        too_big = self.client.post(
            f"/api/v1/applications/{self.app_id}/payments/{self.payment_id}/proof",
            data={"transaction_reference": "nc-toobig"},
            files={"file": ("big.png", PNG_BYTES + b"\x00" * 4096, "image/png")},
        )
        self.assertEqual(too_big.status_code, 413)
        self.assertEqual(len(self.storage.objects), 0)

    def test_duplicate_reference_returns_409_and_cleans_orphan(self):
        first = self.client.post(
            f"/api/v1/applications/{self.app_id}/payments/{self.payment_id}/proof",
            data={"transaction_reference": "NC-DUP-0001"},
            files={"file": ("r1.png", PNG_BYTES, "image/png")},
        )
        self.assertEqual(first.status_code, 201)

        dup = self.client.post(
            f"/api/v1/applications/{self.app_id}/payments/{self.payment_id}/proof",
            data={"transaction_reference": "nc-dup-0001"},
            files={"file": ("r2.png", PNG_BYTES, "image/png")},
        )
        self.assertEqual(dup.status_code, 409)
        self.assertEqual(len(self.storage.deleted_keys), 1)

    def test_staff_review_queue_reject_resubmit_and_approve(self):
        first = self.client.post(
            f"/api/v1/applications/{self.app_id}/payments/{self.payment_id}/proof",
            data={"transaction_reference": "NC-FIRST-01"},
            files={"file": ("r1.png", PNG_BYTES, "image/png")},
        ).json()

        # Staff views review queue with signed URL.
        app.dependency_overrides[get_current_principal] = lambda: self.staff_principal
        queue = self.client.get("/api/v1/payments/proofs/review-queue")
        self.assertEqual(queue.status_code, 200)
        self.assertEqual(queue.headers.get("cache-control"), "no-store")
        self.assertEqual(queue.json()["total"], 1)
        self.assertIn("?exp=120", queue.json()["items"][0]["signed_url"])

        # Reject keeps payment pending so candidate can resubmit.
        rejected = self.client.post(
            f"/api/v1/payments/{self.payment_id}/proof/{first['id']}/verify",
            json={"decision": "reject", "rejection_reason": "Blurry screenshot"},
        )
        self.assertEqual(rejected.status_code, 200)
        self.assertEqual(rejected.json()["status"], "rejected")
        self.assertEqual(self.payment.status, "pending")

        # Candidate resubmits new receipt.
        app.dependency_overrides[get_current_principal] = lambda: self.owner_principal
        second = self.client.post(
            f"/api/v1/applications/{self.app_id}/payments/{self.payment_id}/proof",
            data={"transaction_reference": "NC-SECOND-02"},
            files={"file": ("r2.png", PNG_BYTES, "image/png")},
        ).json()

        # Staff approves -> payment transitions pending -> paid (idempotent on retry).
        app.dependency_overrides[get_current_principal] = lambda: self.staff_principal
        approved = self.client.post(
            f"/api/v1/payments/{self.payment_id}/proof/{second['id']}/verify",
            json={"decision": "approve"},
        )
        self.assertEqual(approved.status_code, 200)
        self.assertEqual(approved.json()["status"], "verified")
        self.assertEqual(self.payment.status, "paid")
        self.assertEqual(self.payment.provider_reference, "NC-SECOND-02")
        self.assertIsNotNone(self.payment.paid_at)

        reapproved = self.client.post(
            f"/api/v1/payments/{self.payment_id}/proof/{second['id']}/verify",
            json={"decision": "approve"},
        )
        self.assertEqual(reapproved.status_code, 200)
        self.assertEqual(reapproved.json()["status"], "verified")
