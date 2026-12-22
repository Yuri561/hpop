from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from enums.media_enums import MediaKind, MediaStatus


class MediaUploadInitRequest(BaseModel):
    """Metadata payload describing an intended upload."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    kind: MediaKind
    content_type: str = Field(min_length=3, max_length=100)
    size_bytes: int = Field(gt=0)


class MediaRecordResponse(BaseModel):
    """Stored media metadata returned to authorized clients."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: UUID
    application_id: UUID
    kind: MediaKind
    status: MediaStatus
    bucket_name: str
    storage_key: str
    content_type: str
    size_bytes: int = Field(ge=0)
    sha256_checksum: str | None = None
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None


class MediaSignedUrlResponse(MediaRecordResponse):
    """Authorized media record paired with a short-lived signed URL."""

    signed_url: str
    expires_in_seconds: int = Field(gt=0)


class MediaListResponse(BaseModel):
    """Paginated/listed media records with short-lived signed URLs."""

    model_config = ConfigDict(extra="forbid")

    application_id: UUID
    items: list[MediaSignedUrlResponse]
    total: int = Field(ge=0)
