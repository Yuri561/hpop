from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from enums.payment_enums import PaymentProviderName, PaymentStatus
from models.payment import Payment


class PaymentRepository:
    """SQLAlchemy 2.0 repository for ``hpop.payments``."""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        *,
        payment_id: UUID,
        application_id: UUID,
        provider: PaymentProviderName,
        order_id: str,
        idempotency_key: str,
        amount: int,
        currency: str = "HTG",
        status: PaymentStatus = PaymentStatus.PENDING,
        redirect_url: str | None = None,
    ) -> Payment:
        record = Payment(
            id=payment_id,
            application_id=application_id,
            provider=provider.value,
            order_id=order_id,
            idempotency_key=idempotency_key,
            amount=amount,
            currency=currency,
            status=status.value,
            redirect_url=redirect_url,
        )
        self.db.add(record)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise
        self.db.refresh(record)
        return record

    def get_by_id(self, payment_id: UUID) -> Payment | None:
        return self.db.get(Payment, payment_id)

    def get_by_order_id(self, order_id: str) -> Payment | None:
        stmt = select(Payment).where(Payment.order_id == order_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_idempotency_key(self, idempotency_key: str) -> Payment | None:
        stmt = select(Payment).where(Payment.idempotency_key == idempotency_key)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_provider_reference(
        self, provider: PaymentProviderName, provider_reference: str
    ) -> Payment | None:
        stmt = select(Payment).where(
            Payment.provider == provider.value,
            Payment.provider_reference == provider_reference,
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list_by_application(
        self,
        application_id: UUID,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Payment], int]:
        total_stmt = select(func.count(Payment.id)).where(
            Payment.application_id == application_id
        )
        total = int(self.db.execute(total_stmt).scalar_one())

        items_stmt = (
            select(Payment)
            .where(Payment.application_id == application_id)
            .order_by(Payment.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        items = list(self.db.execute(items_stmt).scalars().all())
        return items, total

    def set_redirect_url(self, record: Payment, redirect_url: str) -> Payment:
        record.redirect_url = redirect_url
        record.updated_at = datetime.now(timezone.utc)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise
        self.db.refresh(record)
        return record

    def update_status(
        self,
        record: Payment,
        *,
        status: PaymentStatus,
        provider_reference: str | None = None,
        paid_at: datetime | None = None,
    ) -> Payment:
        record.status = status.value
        if provider_reference is not None:
            record.provider_reference = provider_reference
        if paid_at is not None:
            record.paid_at = paid_at
        record.updated_at = datetime.now(timezone.utc)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise
        self.db.refresh(record)
        return record
