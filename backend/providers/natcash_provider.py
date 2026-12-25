from enums.payment_enums import PaymentProviderName
from providers.payment_provider import (
    PaymentInitResult,
    PaymentProviderConfigError,
    PaymentVerificationResult,
)


class NatCashProvider:
    """Fail-closed placeholder adapter for NatCash until an official API spec exists.

    Manual NatCash receipt verification is handled by ``PaymentProofService``.
    """

    provider_name = PaymentProviderName.NATCASH

    def create_payment(self, *, order_id: str, amount_htg: int) -> PaymentInitResult:
        _ = (order_id, amount_htg)
        raise PaymentProviderConfigError(
            "NatCash online checkout API is not configured. Use manual receipt-proof submission."
        )

    def retrieve_by_transaction_id(
        self, transaction_id: str
    ) -> PaymentVerificationResult:
        _ = transaction_id
        raise PaymentProviderConfigError(
            "NatCash online verification API is not configured. Staff must review receipt proof."
        )

    def retrieve_by_order_id(self, order_id: str) -> PaymentVerificationResult:
        _ = order_id
        raise PaymentProviderConfigError(
            "NatCash online verification API is not configured. Staff must review receipt proof."
        )
