from datetime import datetime, timezone
import hashlib
import logging
import os
import tempfile
from uuid import UUID, uuid4

from fastapi import UploadFile
from sqlalchemy.exc import IntegrityError

from enums.media_enums import MediaKind
from enums.payment_enums import (
    ALLOWED_STATUS_TRANSITIONS,
    PaymentProofDecision,
    PaymentProofStatus,
    PaymentProviderName,
    PaymentStatus,
)
from providers.queue_provider import JobKind
from repositories.job_repository import BackgroundJobRepository
from repositories.payment_proof_repository import PaymentProofRepository
from repositories.payment_repository import PaymentRepository
from schemas.payment_proof_schema import (
    PaymentProofCandidateResponse,
    PaymentProofReviewQueueResponse,
    PaymentProofStaffResponse,
)
from services.media_service import (
    CHUNK_SIZE,
    HEADER_SNIFF_BYTES,
    MediaPayloadTooLargeError,
    MediaPersistenceError,
    MediaStorageError,
    MediaUnsupportedTypeError,
    MediaValidationError,
    sniff_media_format,
)
from services.media_storage import MediaStorageProtocol

logger = logging.getLogger(__name__)


class PaymentProofError(Exception):
    """Base error for payment proof failures."""


class PaymentProofNotFoundError(PaymentProofError):
    """Raised when a payment or receipt proof cannot be found."""


class PaymentProofConflictError(PaymentProofError):
    """Raised on duplicate reference, already-settled payment, or invalid transition."""


def normalize_transaction_reference(raw: str) -> str:
    """Normalize a receipt reference for consistent duplicate detection."""
    cleaned = "".join(raw.split()).upper()
    if len(cleaned) < 4 or len(cleaned) > 128:
        raise MediaValidationError("transaction_reference must be 4 to 128 characters.")
    return cleaned


def mask_transaction_reference(reference: str) -> str:
    """Mask a receipt reference so candidates see only the trailing 4 characters."""
    if len(reference) <= 4:
        return "****"
    return f"****{reference[-4:]}"


def build_receipt_object_key(
    application_id: UUID,
    payment_id: UUID,
    proof_id: UUID,
    extension: str,
) -> str:
    """Generate a server-owned opaque path in the restricted receipt bucket."""
    return f"payments/{application_id}/{payment_id}/{proof_id}.{extension}"


def _to_candidate_response(record) -> PaymentProofCandidateResponse:
    return PaymentProofCandidateResponse(
        id=record.id,
        payment_id=record.payment_id,
        application_id=record.application_id,
        provider=PaymentProviderName(record.provider),
        masked_reference=mask_transaction_reference(record.transaction_reference),
        status=PaymentProofStatus(record.status),
        rejection_reason=record.rejection_reason,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def _to_staff_response(
    record,
    *,
    signed_url: str | None = None,
    expires_in_seconds: int | None = None,
) -> PaymentProofStaffResponse:
    return PaymentProofStaffResponse(
        id=record.id,
        payment_id=record.payment_id,
        application_id=record.application_id,
        provider=PaymentProviderName(record.provider),
        submitted_by=record.submitted_by,
        transaction_reference=record.transaction_reference,
        content_type=record.content_type,
        size_bytes=record.size_bytes,
        sha256_checksum=record.sha256_checksum,
        status=PaymentProofStatus(record.status),
        signed_url=signed_url,
        expires_in_seconds=expires_in_seconds if signed_url else None,
        reviewed_by=record.reviewed_by,
        reviewed_at=record.reviewed_at,
        rejection_reason=record.rejection_reason,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


class PaymentProofService:
    """Handles private receipt submission (candidate) and verification (staff only)."""

    def __init__(
        self,
        *,
        proof_repository: PaymentProofRepository,
        payment_repository: PaymentRepository,
        storage: MediaStorageProtocol,
        max_receipt_bytes: int,
        signed_url_ttl_seconds: int,
        job_repository: BackgroundJobRepository | None = None,
    ):
        self.proof_repository = proof_repository
        self.payment_repository = payment_repository
        self.storage = storage
        self.max_receipt_bytes = max_receipt_bytes
        self.signed_url_ttl_seconds = signed_url_ttl_seconds
        self.job_repository = job_repository

    def _cleanup_orphan_object(self, storage_key: str) -> None:
        try:
            self.storage.delete_object(storage_key)
        except Exception:
            logger.exception("receipt_orphan_cleanup_failed object_key=%s", storage_key)
            if self.job_repository is not None:
                try:
                    self.job_repository.enqueue(
                        kind=JobKind.CLEANUP_ORPHAN_MEDIA,
                        payload={"storage_key": storage_key},
                    )
                except Exception:
                    logger.exception("receipt_orphan_enqueue_failed object_key=%s", storage_key)

    async def submit_proof(
        self,
        *,
        application_id: UUID,
        payment_id: UUID,
        submitted_by: UUID,
        transaction_reference: str,
        upload: UploadFile,
    ) -> PaymentProofCandidateResponse:
        """Stream, validate, store in private receipt bucket, and mark ``pending_review``."""
        payment = self.payment_repository.get_by_id(payment_id)
        if payment is None or payment.application_id != application_id:
            raise PaymentProofNotFoundError("Payment not found for this application.")

        if PaymentStatus(payment.status) in {PaymentStatus.PAID, PaymentStatus.REFUNDED}:
            raise PaymentProofConflictError("Payment is already settled.")

        normalized_ref = normalize_transaction_reference(transaction_reference)
        proof_id = uuid4()
        sha256 = hashlib.sha256()
        header = bytearray()
        total_bytes = 0
        staging_path: str | None = None

        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".receipt") as staging_file:
                staging_path = staging_file.name
                while True:
                    chunk = await upload.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    total_bytes += len(chunk)
                    if total_bytes > self.max_receipt_bytes:
                        raise MediaPayloadTooLargeError(
                            f"Receipt exceeds the {self.max_receipt_bytes} byte limit."
                        )
                    if len(header) < HEADER_SNIFF_BYTES:
                        remaining = HEADER_SNIFF_BYTES - len(header)
                        header.extend(chunk[:remaining])
                    sha256.update(chunk)
                    staging_file.write(chunk)

            if total_bytes == 0:
                raise MediaValidationError("Uploaded receipt file is empty.")

            # Receipts must be JPEG, PNG, or WebP images.
            detected = sniff_media_format(bytes(header), MediaKind.PHOTO)
            storage_key = build_receipt_object_key(
                application_id, payment_id, proof_id, detected.extension
            )
            checksum = sha256.hexdigest()

            try:
                self.storage.upload_file(
                    storage_key,
                    staging_path,
                    content_type=detected.content_type,
                )
            except Exception as exc:
                logger.exception(
                    "receipt_upload_storage_failed payment_id=%s proof_id=%s object_key=%s",
                    payment_id,
                    proof_id,
                    storage_key,
                )
                raise MediaStorageError("Unable to store payment receipt right now.") from exc

            try:
                record = self.proof_repository.create(
                    proof_id=proof_id,
                    payment_id=payment_id,
                    application_id=application_id,
                    provider=PaymentProviderName(payment.provider),
                    submitted_by=submitted_by,
                    transaction_reference=normalized_ref,
                    bucket_name=self.storage.bucket_name,
                    storage_key=storage_key,
                    content_type=detected.content_type,
                    size_bytes=total_bytes,
                    sha256_checksum=checksum,
                )
            except IntegrityError as exc:
                self._cleanup_orphan_object(storage_key)
                raise PaymentProofConflictError(
                    "That transaction reference has already been submitted."
                ) from exc
            except Exception as exc:
                self._cleanup_orphan_object(storage_key)
                logger.exception(
                    "receipt_db_create_failed payment_id=%s proof_id=%s object_key=%s",
                    payment_id,
                    proof_id,
                    storage_key,
                )
                raise MediaPersistenceError("Unable to record payment receipt metadata.") from exc
        finally:
            if staging_path and os.path.exists(staging_path):
                try:
                    os.unlink(staging_path)
                except OSError:
                    logger.warning("receipt_staging_cleanup_failed path=%s", staging_path)

        logger.info(
            "receipt_submitted application_id=%s payment_id=%s proof_id=%s bytes=%d status=pending_review",
            application_id,
            payment_id,
            proof_id,
            total_bytes,
        )
        return _to_candidate_response(record)

    def get_candidate_proof_status(
        self, application_id: UUID, payment_id: UUID
    ) -> PaymentProofCandidateResponse:
        """Return masked, status-only receipt card for the owning candidate."""
        record = self.proof_repository.get_latest_by_payment(application_id, payment_id)
        if record is None:
            raise PaymentProofNotFoundError("No receipt proof found for this payment.")
        return _to_candidate_response(record)

    def list_staff_review_queue(
        self,
        *,
        status_filter: PaymentProofStatus | None = PaymentProofStatus.PENDING_REVIEW,
        limit: int = 50,
        offset: int = 0,
    ) -> PaymentProofReviewQueueResponse:
        """Return receipt proofs with batch-signed URLs for authorized staff review only."""
        records, total = self.proof_repository.list_by_status(
            status=status_filter,
            limit=limit,
            offset=offset,
        )
        object_keys = [r.storage_key for r in records]
        try:
            signed_urls = self.storage.create_signed_urls(
                object_keys,
                expires_in=self.signed_url_ttl_seconds,
            )
        except Exception as exc:
            logger.exception("receipt_sign_urls_failed count=%d", len(object_keys))
            raise MediaStorageError("Unable to generate signed receipt URLs.") from exc

        items = [
            _to_staff_response(
                record,
                signed_url=signed_urls.get(record.storage_key),
                expires_in_seconds=self.signed_url_ttl_seconds,
            )
            for record in records
        ]
        return PaymentProofReviewQueueResponse(items=items, total=total)

    def verify_proof(
        self,
        *,
        payment_id: UUID,
        proof_id: UUID,
        reviewed_by: UUID,
        decision: PaymentProofDecision,
        rejection_reason: str | None = None,
    ) -> PaymentProofStaffResponse:
        """Approve or reject a submitted receipt proof (staff only)."""
        proof = self.proof_repository.get_by_id(proof_id)
        if proof is None or proof.payment_id != payment_id:
            raise PaymentProofNotFoundError("Receipt proof not found for this payment.")

        payment = self.payment_repository.get_by_id(payment_id)
        if payment is None:
            raise PaymentProofNotFoundError("Payment not found.")

        current_proof_status = PaymentProofStatus(proof.status)
        if decision is PaymentProofDecision.APPROVE:
            # Idempotent re-approval of an already verified receipt.
            if current_proof_status is PaymentProofStatus.VERIFIED:
                return _to_staff_response(proof)
            if current_proof_status is PaymentProofStatus.REJECTED:
                raise PaymentProofConflictError("Cannot approve a rejected receipt proof.")

            current_payment_status = PaymentStatus(payment.status)
            if PaymentStatus.PAID not in ALLOWED_STATUS_TRANSITIONS.get(
                current_payment_status, frozenset()
            ):
                raise PaymentProofConflictError(
                    f"Cannot mark payment paid from status '{current_payment_status.value}'."
                )

            try:
                self.payment_repository.update_status(
                    payment,
                    status=PaymentStatus.PAID,
                    provider_reference=proof.transaction_reference,
                    paid_at=datetime.now(timezone.utc),
                )
            except IntegrityError as exc:
                raise PaymentProofConflictError(
                    "Transaction reference is already bound to another payment."
                ) from exc

            proof = self.proof_repository.record_review(
                proof,
                status=PaymentProofStatus.VERIFIED,
                reviewed_by=reviewed_by,
                rejection_reason=None,
            )
            logger.info(
                "receipt_verified payment_id=%s proof_id=%s reviewed_by=%s",
                payment_id,
                proof_id,
                reviewed_by,
            )
            return _to_staff_response(proof)

        # REJECT: keep payment pending so candidate can upload a replacement receipt.
        if current_proof_status is PaymentProofStatus.VERIFIED:
            raise PaymentProofConflictError("Cannot reject an already verified receipt proof.")

        proof = self.proof_repository.record_review(
            proof,
            status=PaymentProofStatus.REJECTED,
            reviewed_by=reviewed_by,
            rejection_reason=rejection_reason,
        )
        logger.info(
            "receipt_rejected payment_id=%s proof_id=%s reviewed_by=%s",
            payment_id,
            proof_id,
            reviewed_by,
        )
        return _to_staff_response(proof)
