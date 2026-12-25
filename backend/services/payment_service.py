from datetime import datetime, timezone
import hashlib
import hmac
import logging
import time
from uuid import UUID, uuid4

from sqlalchemy.exc import IntegrityError

from enums.payment_enums import (
    ALLOWED_STATUS_TRANSITIONS,
    PaymentProviderName,
    PaymentStatus,
)
from providers.payment_provider import PaymentProviderError, PaymentProviderProtocol
from providers.provider_registry import PaymentProviderRegistry
from providers.queue_provider import JobKind
from repositories.application_repository import ApplicationRepository
from repositories.job_repository import BackgroundJobRepository, WebhookEventRepository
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


def _parse_timestamp_epoch(raw: str) -> float | None:
    cleaned = raw.strip()
    try:
        return float(int(cleaned))
    except ValueError:
        pass
    try:
        dt = datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()


def verify_webhook_signature(
    raw_body: bytes,
    signature: str | None,
    timestamp_header: str | None,
    secret: str,
    *,
    replay_window_seconds: int = 300,
    now_epoch: float | None = None,
) -> bool:
    """Verify HMAC-SHA256 webhook signature and timestamp within replay window.

    Accepts Unix epoch seconds or ISO-8601 UTC timestamps. Expected signature
    input: ``f"{timestamp_header.strip()}.".encode("utf-8") + raw_body``.
    """
    if not signature or not timestamp_header:
        return False
    parsed_ts = _parse_timestamp_epoch(timestamp_header)
    if parsed_ts is None:
        return False

    current_time = time.time() if now_epoch is None else now_epoch
    if abs(current_time - parsed_ts) > replay_window_seconds:
        return False

    signed_payload = f"{timestamp_header.strip()}.".encode("utf-8") + raw_body
    expected = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    cleaned = signature.strip().removeprefix("sha256=")
    return hmac.compare_digest(expected, cleaned)


class PaymentService:
    """Coordinates server-derived fees, idempotent checkout init, and verified webhooks."""

    def __init__(
        self,
        repository: PaymentRepository,
        application_repository: ApplicationRepository,
        provider: PaymentProviderProtocol | None = None,
        *,
        provider_registry: PaymentProviderRegistry | None = None,
        fee_minor_htg: int = 250,
        fee_adult_htg: int = 500,
        webhook_secret: str | None = None,
        webhook_replay_window_seconds: int = 300,
        webhook_event_repository: WebhookEventRepository | None = None,
        job_repository: BackgroundJobRepository | None = None,
    ):
        self.repository = repository
        self.application_repository = application_repository
        if provider_registry is not None:
            self.provider_registry = provider_registry
        else:
            if provider is None:
                raise ValueError("Either provider or provider_registry must be supplied.")
            registry = PaymentProviderRegistry()
            registry.register(provider, webhook_secret=webhook_secret)
            self.provider_registry = registry
        self.provider = provider
        self.fee_minor_htg = fee_minor_htg
        self.fee_adult_htg = fee_adult_htg
        self.webhook_secret = webhook_secret
        self.webhook_replay_window_seconds = webhook_replay_window_seconds
        self.webhook_event_repository = webhook_event_repository
        self.job_repository = job_repository

    def _enqueue_reconciliation(
        self,
        *,
        order_id: str | None,
        provider: PaymentProviderName,
        transaction_id: str | None = None,
    ) -> None:
        if self.job_repository is None or not order_id:
            return
        payload: dict[str, str] = {"order_id": order_id, "provider": provider.value}
        if transaction_id:
            payload["transaction_id"] = transaction_id
        try:
            self.job_repository.enqueue(
                kind=JobKind.RECONCILE_PAYMENT,
                payload=payload,
            )
        except Exception:
            logger.exception(
                "payment_reconcile_enqueue_failed order_id=%s provider=%s",
                order_id,
                provider.value,
            )

    def _resolve_provider(self, provider_name: PaymentProviderName) -> PaymentProviderProtocol:
        return self.provider_registry.get_adapter(provider_name)

    def _resolve_webhook_secret(self, provider_name: PaymentProviderName) -> str | None:
        return self.provider_registry.get_webhook_secret(provider_name)

    def initialize_payment(
        self,
        application_id: UUID,
        request: PaymentCreateRequest,
    ) -> PaymentResponse:
        """Create an idempotent payment using the requested registered provider."""
        adapter = self._resolve_provider(request.provider)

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

        try:
            record = self.repository.create(
                payment_id=payment_id,
                application_id=application_id,
                provider=adapter.provider_name,
                order_id=order_id,
                idempotency_key=idempotency_key,
                amount=amount_htg,
                currency="HTG",
                status=PaymentStatus.PENDING,
            )
        except IntegrityError as exc:
            # Handle concurrent duplicate create racing on unique idempotency_key.
            existing = self.repository.get_by_idempotency_key(idempotency_key)
            if existing is not None:
                if existing.application_id != application_id:
                    raise PaymentConflictError(
                        "Idempotency key is already bound to a different application."
                    ) from exc
                return PaymentResponse.model_validate(existing)
            raise PaymentConflictError("Payment conflict while creating record.") from exc

        # Manual / NatCash proof rails remain pending until staff verifies a receipt.
        if request.provider in {PaymentProviderName.NATCASH, PaymentProviderName.MANUAL}:
            logger.info(
                "payment_initialized_manual application_id=%s payment_id=%s order_id=%s amount_htg=%d provider=%s",
                application_id,
                payment_id,
                order_id,
                amount_htg,
                request.provider.value,
            )
            return PaymentResponse.model_validate(record)

        try:
            init_result = adapter.create_payment(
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
                adapter.provider_name.value,
            )
            raise

        logger.info(
            "payment_initialized application_id=%s payment_id=%s order_id=%s amount_htg=%d provider=%s",
            application_id,
            payment_id,
            order_id,
            amount_htg,
            adapter.provider_name.value,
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
        timestamp_header: str | None = None,
    ) -> PaymentResponse:
        """Verify signature/timestamp (when configured) and re-query provider before mutating state."""
        adapter = self._resolve_provider(payload.provider)
        secret = self._resolve_webhook_secret(payload.provider)
        if secret and not verify_webhook_signature(
            raw_body,
            signature_header,
            timestamp_header,
            secret,
            replay_window_seconds=self.webhook_replay_window_seconds,
        ):
            raise PaymentSignatureError("Invalid webhook signature or expired timestamp.")

        if self.webhook_event_repository is not None and raw_body:
            ts_part = (timestamp_header or "").strip()
            event_key = hashlib.sha256(
                f"{payload.provider.value}:{ts_part}:".encode("utf-8") + raw_body
            ).hexdigest()
            claimed = self.webhook_event_repository.claim_event(
                event_key=event_key,
                provider=payload.provider.value,
                ttl_seconds=self.webhook_replay_window_seconds,
            )
            if not claimed:
                raise PaymentSignatureError("Duplicate webhook event replay rejected.")

        record = None
        if payload.order_id:
            record = self.repository.get_by_order_id(payload.order_id)
        if record is None and payload.transaction_id:
            record = self.repository.get_by_provider_reference(
                payload.provider, payload.transaction_id
            )

        # Always query the provider authoritatively — never trust webhook body status alone.
        try:
            if payload.transaction_id:
                verification = adapter.retrieve_by_transaction_id(payload.transaction_id)
            else:
                assert payload.order_id is not None
                verification = adapter.retrieve_by_order_id(payload.order_id)
        except PaymentProviderError:
            self._enqueue_reconciliation(
                order_id=record.order_id if record is not None else payload.order_id,
                provider=payload.provider,
                transaction_id=payload.transaction_id,
            )
            raise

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
        try:
            record = self.repository.update_status(
                record,
                status=target_status,
                provider_reference=verification.provider_reference,
                paid_at=paid_at,
            )
        except IntegrityError as exc:
            # Handle concurrent replay racing on unique (provider, provider_reference).
            refreshed = self.repository.get_by_order_id(record.order_id)
            if refreshed is not None and PaymentStatus(refreshed.status) in {
                PaymentStatus.PAID,
                PaymentStatus.REFUNDED,
            }:
                return PaymentResponse.model_validate(refreshed)
            logger.warning(
                "payment_status_integrity_conflict payment_id=%s order_id=%s provider=%s",
                record.id,
                record.order_id,
                adapter.provider_name.value,
            )
            raise PaymentConflictError(
                "Provider transaction reference is already associated with another payment."
            ) from exc
        logger.info(
            "payment_status_updated payment_id=%s order_id=%s status=%s provider=%s",
            record.id,
            record.order_id,
            target_status.value,
            adapter.provider_name.value,
        )
        return PaymentResponse.model_validate(record)
