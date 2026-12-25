from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from enums.payment_enums import (
    PaymentProofDecision,
    PaymentProofStatus,
    PaymentProviderName,
)


class PaymentProofVerifyRequest(BaseModel):
    """Staff decision payload for approving or rejecting a submitted receipt proof."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    decision: PaymentProofDecision
    rejection_reason: str | None = Field(default=None, min_length=3, max_length=500)

    @model_validator(mode="after")
    def require_reason_on_reject(self) -> "PaymentProofVerifyRequest":
        if self.decision is PaymentProofDecision.REJECT and not self.rejection_reason:
            raise ValueError("rejection_reason is required when rejecting a receipt proof.")
        return self


class PaymentProofCandidateResponse(BaseModel):
    """Masked, status-only receipt card returned to candidates (no signed URL or storage key)."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    payment_id: UUID
    application_id: UUID
    provider: PaymentProviderName
    masked_reference: str
    status: PaymentProofStatus
    rejection_reason: str | None = None
    created_at: datetime
    updated_at: datetime


class PaymentProofStaffResponse(BaseModel):
    """Full receipt record with short-lived signed URL for authorized staff review only."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    payment_id: UUID
    application_id: UUID
    provider: PaymentProviderName
    submitted_by: UUID
    transaction_reference: str
    content_type: str
    size_bytes: int = Field(ge=0)
    sha256_checksum: str
    status: PaymentProofStatus
    signed_url: str | None = None
    expires_in_seconds: int | None = None
    reviewed_by: UUID | None = None
    reviewed_at: datetime | None = None
    rejection_reason: str | None = None
    created_at: datetime
    updated_at: datetime


class PaymentProofReviewQueueResponse(BaseModel):
    """Paginated staff review queue for manual/NatCash payment receipts."""

    model_config = ConfigDict(extra="forbid")

    items: list[PaymentProofStaffResponse]
    total: int = Field(ge=0)
