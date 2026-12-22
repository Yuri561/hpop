from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from enums.media_enums import MediaKind, MediaStatus
from models.candidate_media import CandidateMedia


class MediaRepository:
    """SQLAlchemy 2.0 repository for ``hpop.candidate_media`` scoped by ``application_id``."""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        *,
        media_id: UUID,
        application_id: UUID,
        kind: MediaKind,
        status: MediaStatus,
        bucket_name: str,
        storage_key: str,
        content_type: str,
        size_bytes: int,
        sha256_checksum: str | None = None,
    ) -> CandidateMedia:
        record = CandidateMedia(
            id=media_id,
            application_id=application_id,
            kind=kind.value,
            status=status.value,
            bucket_name=bucket_name,
            storage_key=storage_key,
            content_type=content_type,
            size_bytes=size_bytes,
            sha256_checksum=sha256_checksum,
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def get_by_id(
        self,
        application_id: UUID,
        media_id: UUID,
        *,
        include_deleted: bool = False,
    ) -> CandidateMedia | None:
        stmt = select(CandidateMedia).where(
            CandidateMedia.id == media_id,
            CandidateMedia.application_id == application_id,
        )
        if not include_deleted:
            stmt = stmt.where(CandidateMedia.status != MediaStatus.DELETED.value)
        return self.db.execute(stmt).scalar_one_or_none()

    def list_by_application(
        self,
        application_id: UUID,
        *,
        status: MediaStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[CandidateMedia], int]:
        filters = [
            CandidateMedia.application_id == application_id,
            CandidateMedia.status != MediaStatus.DELETED.value,
        ]
        if status is not None:
            filters.append(CandidateMedia.status == status.value)

        total_stmt = select(func.count(CandidateMedia.id)).where(*filters)
        total = int(self.db.execute(total_stmt).scalar_one())

        items_stmt = (
            select(CandidateMedia)
            .where(*filters)
            .order_by(CandidateMedia.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        items = list(self.db.execute(items_stmt).scalars().all())
        return items, total

    def update_status(
        self,
        record: CandidateMedia,
        *,
        status: MediaStatus,
        size_bytes: int | None = None,
        sha256_checksum: str | None = None,
    ) -> CandidateMedia:
        record.status = status.value
        if size_bytes is not None:
            record.size_bytes = size_bytes
        if sha256_checksum is not None:
            record.sha256_checksum = sha256_checksum
        record.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(record)
        return record

    def mark_deleted(self, record: CandidateMedia) -> CandidateMedia:
        now = datetime.now(timezone.utc)
        record.status = MediaStatus.DELETED.value
        record.deleted_at = now
        record.updated_at = now
        self.db.commit()
        self.db.refresh(record)
        return record
