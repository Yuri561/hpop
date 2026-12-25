from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base
from enums.payment_enums import PaymentProviderName, PaymentStatus


class Payment(Base):
    """ORM model for registration fee payments in ``hpop.payments``."""

    __tablename__ = "payments"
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
            f"'{PaymentStatus.PENDING.value}', "
            f"'{PaymentStatus.PAID.value}', "
            f"'{PaymentStatus.FAILED.value}', "
            f"'{PaymentStatus.REFUNDED.value}'"
            ")",
            name="valid_status",
        ),
        CheckConstraint("amount > 0", name="positive_amount"),
        CheckConstraint("currency = 'HTG'", name="htg_currency"),
        UniqueConstraint(
            "provider",
            "provider_reference",
            name="uq_payments_provider_reference",
        ),
        Index(
            "ix_payments_app_status_created",
            "application_id",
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
    application_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("applications.id", ondelete="CASCADE"),
        nullable=False,
    )
    provider: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=PaymentProviderName.MONCASH.value,
    )
    order_id: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    provider_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(
        String(8),
        nullable=False,
        default="HTG",
        server_default=text("'HTG'"),
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=PaymentStatus.PENDING.value,
        server_default=text(f"'{PaymentStatus.PENDING.value}'"),
    )
    redirect_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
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
    paid_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
