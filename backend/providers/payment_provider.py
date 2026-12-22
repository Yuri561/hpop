from dataclasses import dataclass
from typing import Protocol

from enums.payment_enums import PaymentProviderName, PaymentStatus


class PaymentProviderError(Exception):
    """Base error raised when communicating with a payment provider."""


class PaymentProviderConfigError(PaymentProviderError):
    """Raised when required provider credentials or configuration are missing."""


class PaymentProviderAuthError(PaymentProviderError):
    """Raised when provider authentication fails."""


@dataclass(frozen=True)
class PaymentInitResult:
    """Result returned by a provider after initializing a checkout session."""

    provider: PaymentProviderName
    order_id: str
    payment_token: str
    redirect_url: str
    expires_in_seconds: int | None = None


@dataclass(frozen=True)
class PaymentVerificationResult:
    """Authoritative payment state retrieved directly from the provider."""

    provider: PaymentProviderName
    order_id: str | None
    provider_reference: str | None
    amount_htg: int | None
    currency: str
    status: PaymentStatus
    raw_message: str | None = None


class PaymentProviderProtocol(Protocol):
    """Collection & verification contract implemented by payment adapters."""

    provider_name: PaymentProviderName

    def create_payment(self, *, order_id: str, amount_htg: int) -> PaymentInitResult:
        ...

    def retrieve_by_transaction_id(
        self, transaction_id: str
    ) -> PaymentVerificationResult:
        ...

    def retrieve_by_order_id(self, order_id: str) -> PaymentVerificationResult:
        ...
