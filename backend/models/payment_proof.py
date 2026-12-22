from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base
from enums.payment_enums import PaymentProofStatus, PaymentProviderName


class PaymentProof(Base):
    """Manual / NatCash receipt evidence awaiting staff verification (``hpop.payment_proofs``)."""

    __tablename__ = "payment_proofs"
    __table_args__ = (
        CheckConstraint(
            "provider IN ("
            f"'{PaymentProviderName.MONCASH.value}', "
            f"'{PaymentProviderName.LAJANCASH.value}', "
            f"'{PaymentProviderName.NATCASH.value}', "
            f"'{PaymentProviderName.MANUAL.value}'"
            ")",
            name="valid_provider",
        ),
        CheckConstraint(
            "status IN ("
            f"'{PaymentProofStatus.PENDING_REVIEW.value}', "
            f"'{PaymentProofStatus.VERIFIED.value}', "
            f"'{PaymentProofStatus.REJECTED.value}'"
            ")",
            name="valid_status",
        ),
        CheckConstraint("size_bytes >= 0", name="non_negative_size"),
        CheckConstraint("char_length(sha256_checksum) = 64", name="sha256_length"),
        UniqueConstraint(
            "provider",
            "transaction_reference",
            name="uq_payment_proofs_provider_ref",
        ),
        Index(
            "ix_payment_proofs_payment_created",
            "payment_id",
            text("created_at DESC"),
        ),
        Index(
            "ix_payment_proofs_status_created",
            "status",
            text("created_at DESC"),
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
        server_default=func.gen_random_uuid(),
    )
    payment_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("payments.id", ondelete="CASCADE"),
        nullable=False,
    )
    application_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("applications.id", ondelete="CASCADE"),
        nullable=False,
    )
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    submitted_by: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    transaction_reference: Mapped[str] = mapped_column(String(128), nullable=False)
    bucket_name: Mapped[str] = mapped_column(String(100), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256_checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=PaymentProofStatus.PENDING_REVIEW.value,
        server_default=text(f"'{PaymentProofStatus.PENDING_REVIEW.value}'"),
    )
    reviewed_by: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
