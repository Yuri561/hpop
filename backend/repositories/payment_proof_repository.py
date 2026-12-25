from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from enums.payment_enums import PaymentProofStatus, PaymentProviderName
from models.payment_proof import PaymentProof


class PaymentProofRepository:
    """SQLAlchemy 2.0 repository for ``hpop.payment_proofs``."""

    def __init__(self, db: Session):
        self.db = db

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
    ) -> PaymentProof:
        record = PaymentProof(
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
        )
        self.db.add(record)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise
        self.db.refresh(record)
        return record

    def get_by_id(self, proof_id: UUID) -> PaymentProof | None:
        return self.db.get(PaymentProof, proof_id)

    def get_latest_by_payment(
        self, application_id: UUID, payment_id: UUID
    ) -> PaymentProof | None:
        stmt = (
            select(PaymentProof)
            .where(
                PaymentProof.application_id == application_id,
                PaymentProof.payment_id == payment_id,
            )
            .order_by(PaymentProof.created_at.desc())
            .limit(1)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list_by_status(
        self,
        *,
        status: PaymentProofStatus | None = PaymentProofStatus.PENDING_REVIEW,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[PaymentProof], int]:
        filters = []
        if status is not None:
            filters.append(PaymentProof.status == status.value)

        total_stmt = select(func.count(PaymentProof.id)).where(*filters)
        total = int(self.db.execute(total_stmt).scalar_one())

        items_stmt = (
            select(PaymentProof)
            .where(*filters)
            .order_by(PaymentProof.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        items = list(self.db.execute(items_stmt).scalars().all())
        return items, total

    def record_review(
        self,
        record: PaymentProof,
        *,
        status: PaymentProofStatus,
        reviewed_by: UUID,
        rejection_reason: str | None = None,
    ) -> PaymentProof:
        now = datetime.now(timezone.utc)
        record.status = status.value
        record.reviewed_by = reviewed_by
        record.reviewed_at = now
        record.rejection_reason = rejection_reason
        record.updated_at = now
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise
        self.db.refresh(record)
        return record
