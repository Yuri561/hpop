from dataclasses import dataclass
import hashlib
import logging
import os
import tempfile
from uuid import UUID, uuid4

from fastapi import UploadFile

from enums.media_enums import MediaKind, MediaStatus
from providers.queue_provider import JobKind
from repositories.job_repository import BackgroundJobRepository
from repositories.media_repository import MediaRepository
from schemas.media_schema import (
    MediaListResponse,
    MediaRecordResponse,
    MediaSignedUrlResponse,
)
from services.media_storage import MediaStorageProtocol

logger = logging.getLogger(__name__)

CHUNK_SIZE = 1024 * 1024  # 1 MiB
HEADER_SNIFF_BYTES = 32
_MP4_BRANDS = {b"isom", b"iso2", b"mp41", b"mp42", b"M4V ", b"avc1", b"dash", b"mp71"}


class MediaError(Exception):
    """Base error for media domain failures."""


class MediaNotFoundError(MediaError):
    """Raised when a media record does not exist for the given application."""


class MediaPayloadTooLargeError(MediaError):
    """Raised when an uploaded file exceeds the configured per-kind limit."""


class MediaUnsupportedTypeError(MediaError):
    """Raised when magic bytes do not match an allowed format for the kind."""


class MediaValidationError(MediaError):
    """Raised for invalid/empty uploads."""


class MediaStorageError(MediaError):
    """Raised when private object storage upload, delete, or signing fails."""


class MediaPersistenceError(MediaError):
    """Raised when database persistence or finalization fails."""


@dataclass(frozen=True)
class DetectedFormat:
    content_type: str
    extension: str


def sniff_media_format(header: bytes, kind: MediaKind) -> DetectedFormat:
    """Detect and validate actual media format from file magic bytes."""
    if kind is MediaKind.PHOTO:
        if header.startswith(b"\xff\xd8\xff"):
            return DetectedFormat(content_type="image/jpeg", extension="jpg")
        if header.startswith(b"\x89PNG\r\n\x1a\n"):
            return DetectedFormat(content_type="image/png", extension="png")
        if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
            return DetectedFormat(content_type="image/webp", extension="webp")
        raise MediaUnsupportedTypeError("Only JPEG, PNG, and WebP photos are allowed.")

    if kind is MediaKind.AUDITION_VIDEO:
        if len(header) >= 12 and header[4:8] == b"ftyp":
            brand = header[8:12]
            if brand == b"qt  ":
                return DetectedFormat(content_type="video/quicktime", extension="mov")
            if brand in _MP4_BRANDS:
                return DetectedFormat(content_type="video/mp4", extension="mp4")
        if header.startswith(b"\x1a\x45\xdf\xa3"):
            return DetectedFormat(content_type="video/webm", extension="webm")
        raise MediaUnsupportedTypeError(
            "Only MP4, MOV, and WebM audition videos are allowed."
        )

    raise MediaUnsupportedTypeError(f"Unsupported media kind: {kind}")


def build_object_key(
    application_id: UUID,
    kind: MediaKind,
    media_id: UUID,
    extension: str,
) -> str:
    """Generate a server-owned opaque storage key (never uses client filenames)."""
    return f"applications/{application_id}/{kind.value}/{media_id}.{extension}"


class MediaService:
    """Orchestrates validated streaming uploads, signed URLs, and deletion."""

    def __init__(
        self,
        repository: MediaRepository,
        storage: MediaStorageProtocol,
        *,
        max_photo_bytes: int,
        max_video_bytes: int,
        signed_url_ttl_seconds: int,
        job_repository: BackgroundJobRepository | None = None,
    ):
        self.repository = repository
        self.storage = storage
        self.max_photo_bytes = max_photo_bytes
        self.max_video_bytes = max_video_bytes
        self.signed_url_ttl_seconds = signed_url_ttl_seconds
        self.job_repository = job_repository

    def _enqueue_orphan_cleanup(
        self,
        *,
        application_id: UUID,
        media_id: UUID,
        storage_key: str,
    ) -> None:
        if self.job_repository is None:
            return
        try:
            self.job_repository.enqueue(
                kind=JobKind.CLEANUP_ORPHAN_MEDIA,
                payload={
                    "application_id": str(application_id),
                    "media_id": str(media_id),
                    "storage_key": storage_key,
                },
            )
        except Exception:
            logger.exception(
                "media_orphan_enqueue_failed application_id=%s media_id=%s object_key=%s",
                application_id,
                media_id,
                storage_key,
            )

    def _max_bytes_for_kind(self, kind: MediaKind) -> int:
        if kind is MediaKind.PHOTO:
            return self.max_photo_bytes
        return self.max_video_bytes

    async def upload_media(
        self,
        application_id: UUID,
        kind: MediaKind,
        upload: UploadFile,
    ) -> MediaRecordResponse:
        """Stream, sniff magic bytes, hash, upload to private bucket, and persist metadata."""
        max_bytes = self._max_bytes_for_kind(kind)
        media_id = uuid4()
        sha256 = hashlib.sha256()
        header = bytearray()
        total_bytes = 0

        staging_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".upload") as staging_file:
                staging_path = staging_file.name
                while True:
                    chunk = await upload.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    total_bytes += len(chunk)
                    if total_bytes > max_bytes:
                        raise MediaPayloadTooLargeError(
                            f"File exceeds the {max_bytes} byte limit for {kind.value}."
                        )
                    if len(header) < HEADER_SNIFF_BYTES:
                        remaining = HEADER_SNIFF_BYTES - len(header)
                        header.extend(chunk[:remaining])
                    sha256.update(chunk)
                    staging_file.write(chunk)

            if total_bytes == 0:
                raise MediaValidationError("Uploaded file is empty.")

            detected = sniff_media_format(bytes(header), kind)
            storage_key = build_object_key(
                application_id, kind, media_id, detected.extension
            )
            checksum = sha256.hexdigest()

            record = self.repository.create(
                media_id=media_id,
                application_id=application_id,
                kind=kind,
                status=MediaStatus.PENDING_UPLOAD,
                bucket_name=self.storage.bucket_name,
                storage_key=storage_key,
                content_type=detected.content_type,
                size_bytes=total_bytes,
                sha256_checksum=checksum,
            )

            try:
                self.storage.upload_file(
                    storage_key,
                    staging_path,
                    content_type=detected.content_type,
                )
            except Exception as exc:
                try:
                    self.repository.mark_deleted(record)
                except Exception:
                    logger.exception(
                        "media_rollback_mark_deleted_failed application_id=%s media_id=%s object_key=%s",
                        application_id,
                        media_id,
                        storage_key,
                    )
                logger.exception(
                    "media_upload_storage_failed application_id=%s media_id=%s object_key=%s bytes=%d",
                    application_id,
                    media_id,
                    storage_key,
                    total_bytes,
                )
                raise MediaStorageError("Unable to store uploaded media right now.") from exc

            try:
                record = self.repository.update_status(
                    record,
                    status=MediaStatus.READY,
                    size_bytes=total_bytes,
                    sha256_checksum=checksum,
                )
            except Exception as exc:
                try:
                    self.storage.delete_object(storage_key)
                except Exception:
                    logger.exception(
                        "media_orphan_cleanup_failed application_id=%s media_id=%s object_key=%s",
                        application_id,
                        media_id,
                        storage_key,
                    )
                    self._enqueue_orphan_cleanup(
                        application_id=application_id,
                        media_id=media_id,
                        storage_key=storage_key,
                    )
                logger.exception(
                    "media_upload_db_finalize_failed application_id=%s media_id=%s object_key=%s",
                    application_id,
                    media_id,
                    storage_key,
                )
                raise MediaPersistenceError("Unable to finalize media metadata.") from exc
        finally:
            if staging_path and os.path.exists(staging_path):
                try:
                    os.unlink(staging_path)
                except OSError:
                    logger.warning("media_staging_cleanup_failed path=%s", staging_path)

        logger.info(
            "media_upload_succeeded application_id=%s media_id=%s object_key=%s bytes=%d outcome=ready",
            application_id,
            media_id,
            storage_key,
            total_bytes,
        )
        return MediaRecordResponse.model_validate(record)

    def list_media(
        self,
        application_id: UUID,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> MediaListResponse:
        """Return authorized media records with batch-minted short-lived signed URLs."""
        records, total = self.repository.list_by_application(
            application_id,
            status=MediaStatus.READY,
            limit=limit,
            offset=offset,
        )
        object_keys = [r.storage_key for r in records]
        try:
            signed_urls = self.storage.create_signed_urls(
                object_keys,
                expires_in=self.signed_url_ttl_seconds,
            )
        except Exception as exc:
            logger.exception(
                "media_sign_urls_failed application_id=%s count=%d",
                application_id,
                len(object_keys),
            )
            raise MediaStorageError("Unable to generate signed media URLs.") from exc

        items: list[MediaSignedUrlResponse] = []
        for record in records:
            signed_url = signed_urls.get(record.storage_key)
            if not signed_url:
                continue
            base = MediaRecordResponse.model_validate(record).model_dump()
            items.append(
                MediaSignedUrlResponse(
                    **base,
                    signed_url=signed_url,
                    expires_in_seconds=self.signed_url_ttl_seconds,
                )
            )

        return MediaListResponse(
            application_id=application_id,
            items=items,
            total=total,
        )

    def delete_media(self, application_id: UUID, media_id: UUID) -> None:
        """Remove object from private storage and soft-delete metadata record."""
        record = self.repository.get_by_id(application_id, media_id)
        if record is None:
            raise MediaNotFoundError("Media record not found.")

        try:
            self.storage.delete_object(record.storage_key)
        except Exception as exc:
            logger.exception(
                "media_delete_storage_failed application_id=%s media_id=%s object_key=%s",
                application_id,
                media_id,
                record.storage_key,
            )
            self._enqueue_orphan_cleanup(
                application_id=application_id,
                media_id=media_id,
                storage_key=record.storage_key,
            )
            raise MediaStorageError("Unable to delete media object; cleanup queued.") from exc
        self.repository.mark_deleted(record)
        logger.info(
            "media_delete_succeeded application_id=%s media_id=%s object_key=%s bytes=%d outcome=deleted",
            application_id,
            media_id,
            record.storage_key,
            record.size_bytes,
        )
