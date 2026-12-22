from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base
from enums.media_enums import MediaKind, MediaStatus


class CandidateMedia(Base):
    """ORM model for private candidate media metadata in ``hpop.candidate_media``."""

    __tablename__ = "candidate_media"
    __table_args__ = (
        CheckConstraint(
            f"kind IN ('{MediaKind.PHOTO.value}', '{MediaKind.AUDITION_VIDEO.value}')",
            name="valid_kind",
        ),
        CheckConstraint(
            "status IN ("
            f"'{MediaStatus.PENDING_UPLOAD.value}', "
            f"'{MediaStatus.UPLOADED.value}', "
            f"'{MediaStatus.QUARANTINED.value}', "
            f"'{MediaStatus.READY.value}', "
            f"'{MediaStatus.DELETED.value}'"
            ")",
            name="valid_status",
        ),
        CheckConstraint("size_bytes >= 0", name="non_negative_size"),
        CheckConstraint(
            "sha256_checksum IS NULL OR char_length(sha256_checksum) = 64",
            name="sha256_length",
        ),
        Index(
            "ix_candidate_media_app_status_created",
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
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=MediaStatus.PENDING_UPLOAD.value,
        server_default=text(f"'{MediaStatus.PENDING_UPLOAD.value}'"),
    )
    bucket_name: Mapped[str] = mapped_column(String(100), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    sha256_checksum: Mapped[str | None] = mapped_column(String(64), nullable=True)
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
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
