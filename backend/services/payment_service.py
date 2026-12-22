from datetime import datetime, timezone
import hashlib
import hmac
import logging
from uuid import UUID, uuid4

from enums.payment_enums import (
    ALLOWED_STATUS_TRANSITIONS,
    PaymentProviderName,
    PaymentStatus,
)
from providers.payment_provider import PaymentProviderProtocol
from repositories.application_repository import ApplicationRepository
from repositories.payment_repository import PaymentRepository
from schemas.payment_schema import (
    PaymentCreateRequest,
    PaymentListResponse,
    PaymentResponse,
    PaymentWebhookRequest,
)

logger = logging.getLogger(__name__)


class PaymentError(Exception):
    """Base error for payment domain failures."""


class PaymentNotFoundError(PaymentError):
    """Raised when an application or payment record cannot be found."""


class PaymentValidationError(PaymentError):
    """Raised when fee eligibility or request validation fails."""


class PaymentConflictError(PaymentError):
    """Raised on idempotency mismatch, amount mismatch, or invalid transition."""


class PaymentSignatureError(PaymentError):
    """Raised when a webhook signature check fails."""


def compute_registration_fee_htg(
    age: int,
    *,
    fee_minor_htg: int = 250,
    fee_adult_htg: int = 500,
) -> int:
    """Compute the registration fee strictly on the server from verified candidate age."""
    if 12 <= age <= 15:
        return fee_minor_htg
    if 16 <= age <= 25:
        return fee_adult_htg
    raise PaymentValidationError(f"Candidate age {age} is outside the eligible range (12–25).")


def verify_hmac_signature(raw_body: bytes, signature: str | None, secret: str) -> bool:
    """Verify hex-encoded HMAC-SHA256 webhook signature using constant-time comparison."""
    if not signature:
        return False
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    cleaned = signature.strip().removeprefix("sha256=")
    return hmac.compare_digest(expected, cleaned)


class PaymentService:
    """Coordinates server-derived fees, idempotent checkout init, and verified webhooks."""

    def __init__(
        self,
        repository: PaymentRepository,
        application_repository: ApplicationRepository,
        provider: PaymentProviderProtocol,
        *,
        fee_minor_htg: int = 250,
        fee_adult_htg: int = 500,
        webhook_secret: str | None = None,
    ):
        self.repository = repository
        self.application_repository = application_repository
        self.provider = provider
        self.fee_minor_htg = fee_minor_htg
        self.fee_adult_htg = fee_adult_htg
        self.webhook_secret = webhook_secret

    def initialize_payment(
        self,
        application_id: UUID,
        request: PaymentCreateRequest,
    ) -> PaymentResponse:
        """Create an idempotent MonCash payment for the verified candidate's fee."""
        if request.provider != self.provider.provider_name:
            raise PaymentValidationError(
                f"Provider '{request.provider.value}' is not enabled on this endpoint yet."
            )

        if request.idempotency_key:
            existing = self.repository.get_by_idempotency_key(request.idempotency_key)
            if existing is not None:
                if existing.application_id != application_id:
                    raise PaymentConflictError(
                        "Idempotency key is already bound to a different application."
                    )
                return PaymentResponse.model_validate(existing)

        age = self.application_repository.get_candidate_age(application_id)
        if age is None:
            raise PaymentNotFoundError("Application or linked candidate not found.")

        amount_htg = compute_registration_fee_htg(
            age,
            fee_minor_htg=self.fee_minor_htg,
            fee_adult_htg=self.fee_adult_htg,
        )
        payment_id = uuid4()
        order_id = f"hpop-{payment_id.hex}"
        idempotency_key = request.idempotency_key or order_id

        record = self.repository.create(
            payment_id=payment_id,
            application_id=application_id,
            provider=self.provider.provider_name,
            order_id=order_id,
            idempotency_key=idempotency_key,
            amount=amount_htg,
            currency="HTG",
            status=PaymentStatus.PENDING,
        )

        try:
            init_result = self.provider.create_payment(
                order_id=order_id,
                amount_htg=amount_htg,
            )
            record = self.repository.set_redirect_url(record, init_result.redirect_url)
        except Exception:
            self.repository.update_status(record, status=PaymentStatus.FAILED)
            logger.exception(
                "payment_init_failed application_id=%s payment_id=%s order_id=%s provider=%s",
                application_id,
                payment_id,
                order_id,
                self.provider.provider_name.value,
            )
            raise

        logger.info(
            "payment_initialized application_id=%s payment_id=%s order_id=%s amount_htg=%d provider=%s",
            application_id,
            payment_id,
            order_id,
            amount_htg,
            self.provider.provider_name.value,
        )
        return PaymentResponse.model_validate(record)

    def list_payments(
        self,
        application_id: UUID,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> PaymentListResponse:
        records, total = self.repository.list_by_application(
            application_id,
            limit=limit,
            offset=offset,
        )
        return PaymentListResponse(
            application_id=application_id,
            items=[PaymentResponse.model_validate(r) for r in records],
            total=total,
        )

    def verify_and_record_webhook(
        self,
        payload: PaymentWebhookRequest,
        *,
        raw_body: bytes = b"",
        signature_header: str | None = None,
    ) -> PaymentResponse:
        """Verify payment status directly with the provider before mutating local state."""
        if self.webhook_secret and not verify_hmac_signature(
            raw_body, signature_header, self.webhook_secret
        ):
            raise PaymentSignatureError("Invalid webhook signature.")

        if payload.provider != self.provider.provider_name:
            raise PaymentValidationError(
                f"Provider '{payload.provider.value}' is not enabled on this webhook."
            )

        record = None
        if payload.order_id:
            record = self.repository.get_by_order_id(payload.order_id)
        if record is None and payload.transaction_id:
            record = self.repository.get_by_provider_reference(
                payload.provider, payload.transaction_id
            )

        # Always query the provider authoritatively — never trust webhook body status alone.
        if payload.transaction_id:
            verification = self.provider.retrieve_by_transaction_id(payload.transaction_id)
        else:
            assert payload.order_id is not None
            verification = self.provider.retrieve_by_order_id(payload.order_id)

        if record is None and verification.order_id:
            record = self.repository.get_by_order_id(verification.order_id)
        if record is None:
            raise PaymentNotFoundError("Payment record not found.")

        current_status = PaymentStatus(record.status)
        if current_status in {PaymentStatus.PAID, PaymentStatus.REFUNDED}:
            # Idempotent replay handling: never double-process a settled payment.
            logger.info(
                "payment_webhook_duplicate payment_id=%s order_id=%s status=%s",
                record.id,
                record.order_id,
                current_status.value,
            )
            return PaymentResponse.model_validate(record)

        if verification.currency != record.currency or (
            verification.amount_htg is not None and verification.amount_htg != record.amount
        ):
            logger.warning(
                "payment_amount_mismatch payment_id=%s order_id=%s expected=%d got=%s",
                record.id,
                record.order_id,
                record.amount,
                verification.amount_htg,
            )
            raise PaymentConflictError(
                "Provider-verified payment amount or currency does not match expected fee."
            )

        target_status = verification.status
        if target_status == current_status:
            return PaymentResponse.model_validate(record)

        allowed = ALLOWED_STATUS_TRANSITIONS.get(current_status, frozenset())
        if target_status not in allowed:
            raise PaymentConflictError(
                f"Cannot transition payment from '{current_status.value}' to '{target_status.value}'."
            )

        paid_at = datetime.now(timezone.utc) if target_status == PaymentStatus.PAID else None
        record = self.repository.update_status(
            record,
            status=target_status,
            provider_reference=verification.provider_reference,
            paid_at=paid_at,
        )
        logger.info(
            "payment_status_updated payment_id=%s order_id=%s status=%s provider=%s",
            record.id,
            record.order_id,
            target_status.value,
            self.provider.provider_name.value,
        )
        return PaymentResponse.model_validate(record)
