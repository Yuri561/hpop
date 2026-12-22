from datetime import datetime
from uuid import UUID

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, model_validator

from enums.payment_enums import PaymentProviderName, PaymentStatus


class PaymentCreateRequest(BaseModel):
    """Initialize a registration-fee payment.

    Amounts, currencies, and card/PIN/credential fields are strictly forbidden —
    fees are always derived on the server from the verified candidate's age.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    provider: PaymentProviderName = PaymentProviderName.MONCASH
    idempotency_key: str | None = Field(default=None, min_length=8, max_length=128)


class PaymentWebhookRequest(BaseModel):
    """Webhook / callback payload identifying a payment to re-verify server-side."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, populate_by_name=True)

    provider: PaymentProviderName = PaymentProviderName.MONCASH
    transaction_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=128,
        validation_alias=AliasChoices("transaction_id", "transactionId", "transactionld"),
    )
    order_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=128,
        validation_alias=AliasChoices("order_id", "orderId", "orderld"),
    )

    @model_validator(mode="after")
    def require_reference(self) -> "PaymentWebhookRequest":
        if not self.transaction_id and not self.order_id:
            raise ValueError("Either transaction_id or order_id must be provided.")
        return self


class PaymentResponse(BaseModel):
    """Stored payment record returned to authorized callers."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: UUID
    application_id: UUID
    provider: PaymentProviderName
    order_id: str
    provider_reference: str | None = None
    amount: int = Field(gt=0)
    currency: str
    status: PaymentStatus
    redirect_url: str | None = None
    created_at: datetime
    updated_at: datetime
    paid_at: datetime | None = None


class PaymentListResponse(BaseModel):
    """Paginated payment history for an application."""

    model_config = ConfigDict(extra="forbid")

    application_id: UUID
    items: list[PaymentResponse]
    total: int = Field(ge=0)
