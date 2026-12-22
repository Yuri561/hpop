from datetime import datetime, timezone
import hashlib
from pathlib import Path
from types import SimpleNamespace
from typing import BinaryIO
import unittest
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from dependencies.media_dependencies import (
    AuthPrincipal,
    get_application_repository,
    get_current_principal,
    get_media_service,
)
from enums.media_enums import MediaKind, MediaStatus
from main import app
from services.media_service import (
    MediaService,
    MediaUnsupportedTypeError,
    sniff_media_format,
)

JPEG_BYTES = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01" + b"\x00" * 64
PNG_BYTES = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + b"\x00" * 64
WEBP_BYTES = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 64
MP4_BYTES = b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00" + b"\x00" * 64
MOV_BYTES = b"\x00\x00\x00\x14ftypqt  \x20\x05\x03\x00" + b"\x00" * 64
WEBM_BYTES = b"\x1a\x45\xdf\xa3\x9f\x42\x86\x81\x01" + b"\x00" * 64


class FakeMediaRepository:
    def __init__(self, *, fail_on_finalize: bool = False):
        self.records: dict[UUID, SimpleNamespace] = {}
        self.fail_on_finalize = fail_on_finalize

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
    ) -> SimpleNamespace:
        now = datetime.now(timezone.utc)
        rec = SimpleNamespace(
            id=media_id,
            application_id=application_id,
            kind=kind.value,
            status=status.value,
            bucket_name=bucket_name,
            storage_key=storage_key,
            content_type=content_type,
            size_bytes=size_bytes,
            sha256_checksum=sha256_checksum,
            created_at=now,
            updated_at=now,
            deleted_at=None,
        )
        self.records[media_id] = rec
        return rec

    def get_by_id(
        self,
        application_id: UUID,
        media_id: UUID,
        *,
        include_deleted: bool = False,
    ) -> SimpleNamespace | None:
        rec = self.records.get(media_id)
        if rec is None or rec.application_id != application_id:
            return None
        if not include_deleted and rec.status == MediaStatus.DELETED.value:
            return None
        return rec

    def list_by_application(
        self,
        application_id: UUID,
        *,
        status: MediaStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[SimpleNamespace], int]:
        matched = [
            rec
            for rec in self.records.values()
            if rec.application_id == application_id
            and rec.status != MediaStatus.DELETED.value
            and (status is None or rec.status == status.value)
        ]
        matched.sort(key=lambda r: r.created_at, reverse=True)
        return matched[offset : offset + limit], len(matched)

    def update_status(
        self,
        record: SimpleNamespace,
        *,
        status: MediaStatus,
        size_bytes: int | None = None,
        sha256_checksum: str | None = None,
    ) -> SimpleNamespace:
        if self.fail_on_finalize:
            raise RuntimeError("Simulated DB finalize failure")
        record.status = status.value
        if size_bytes is not None:
            record.size_bytes = size_bytes
        if sha256_checksum is not None:
            record.sha256_checksum = sha256_checksum
        record.updated_at = datetime.now(timezone.utc)
        return record

    def mark_deleted(self, record: SimpleNamespace) -> SimpleNamespace:
        now = datetime.now(timezone.utc)
        record.status = MediaStatus.DELETED.value
        record.deleted_at = now
        record.updated_at = now
        return record


class FakeApplicationRepository:
    def __init__(self, ownership: dict[UUID, UUID]):
        self.ownership = ownership

    def is_owned_by(self, application_id: UUID, owner_id: UUID) -> bool:
        return self.ownership.get(application_id) == owner_id


class FakeMediaStorage:
    def __init__(self, *, fail_on_upload: bool = False, fail_on_sign: bool = False):
        self.bucket_name = "hpop-candidate-media-private"
        self.objects: dict[str, tuple[bytes, str]] = {}
        self.deleted_keys: list[str] = []
        self.sign_calls = 0
        self.fail_on_upload = fail_on_upload
        self.fail_on_sign = fail_on_sign

    def upload_file(
        self,
        object_key: str,
        file_source: BinaryIO | Path | str,
        *,
        content_type: str,
    ) -> None:
        if self.fail_on_upload:
            raise RuntimeError("Simulated storage upload failure")
        if isinstance(file_source, (str, Path)):
            data = Path(file_source).read_bytes()
        else:
            file_source.seek(0)
            data = file_source.read()
        self.objects[object_key] = (data, content_type)

    def delete_object(self, object_key: str) -> None:
        self.deleted_keys.append(object_key)
        self.objects.pop(object_key, None)

    def create_signed_urls(
        self,
        object_keys: list[str],
        *,
        expires_in: int,
    ) -> dict[str, str]:
        if self.fail_on_sign:
            raise RuntimeError("Simulated storage sign failure")
        self.sign_calls += 1
        return {
            key: f"https://signed.example.local/{key}?exp={expires_in}"
            for key in object_keys
            if key in self.objects
        }


class MediaSniffTestCase(unittest.TestCase):
    def test_valid_photo_signatures(self):
        self.assertEqual(sniff_media_format(JPEG_BYTES, MediaKind.PHOTO).extension, "jpg")
        self.assertEqual(sniff_media_format(PNG_BYTES, MediaKind.PHOTO).extension, "png")
        self.assertEqual(sniff_media_format(WEBP_BYTES, MediaKind.PHOTO).extension, "webp")

    def test_valid_video_signatures(self):
        self.assertEqual(sniff_media_format(MP4_BYTES, MediaKind.AUDITION_VIDEO).extension, "mp4")
        self.assertEqual(sniff_media_format(MOV_BYTES, MediaKind.AUDITION_VIDEO).extension, "mov")
        self.assertEqual(sniff_media_format(WEBM_BYTES, MediaKind.AUDITION_VIDEO).extension, "webm")

    def test_rejects_mismatched_kind(self):
        with self.assertRaises(MediaUnsupportedTypeError):
            sniff_media_format(MP4_BYTES, MediaKind.PHOTO)
        with self.assertRaises(MediaUnsupportedTypeError):
            sniff_media_format(JPEG_BYTES, MediaKind.AUDITION_VIDEO)


class MediaAPITestCase(unittest.TestCase):
    def setUp(self):
        self.application_id = uuid4()
        self.other_application_id = uuid4()
        self.repo = FakeMediaRepository()
        self.storage = FakeMediaStorage()
        self.service = MediaService(
            repository=self.repo,
            storage=self.storage,
            max_photo_bytes=1024,
            max_video_bytes=4096,
            signed_url_ttl_seconds=120,
        )
        self.owner_id = uuid4()
        self.owner_principal = AuthPrincipal(
            user_id=self.owner_id,
            role="candidate",
            application_ids=frozenset({self.application_id}),
        )
        self.app_repo = FakeApplicationRepository(
            {
                self.application_id: self.owner_id,
                self.other_application_id: uuid4(),
            }
        )
        app.dependency_overrides[get_media_service] = lambda: self.service
        app.dependency_overrides[get_current_principal] = lambda: self.owner_principal
        app.dependency_overrides[get_application_repository] = lambda: self.app_repo
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()

    def test_unauthenticated_request_returns_401(self):
        app.dependency_overrides.pop(get_current_principal, None)
        response = self.client.get(f"/api/v1/applications/{self.application_id}/media")
        self.assertEqual(response.status_code, 401)

    def test_non_owner_returns_403(self):
        response = self.client.get(
            f"/api/v1/applications/{self.other_application_id}/media"
        )
        self.assertEqual(response.status_code, 403)

    def test_upload_list_and_delete_media_lifecycle(self):
        upload_resp = self.client.post(
            f"/api/v1/applications/{self.application_id}/media",
            data={"kind": "photo"},
            files={"file": ("../../evil-name.png", JPEG_BYTES, "application/octet-stream")},
        )
        self.assertEqual(upload_resp.status_code, 201)
        created = upload_resp.json()

        self.assertEqual(created["status"], "ready")
        self.assertEqual(created["content_type"], "image/jpeg")
        self.assertEqual(created["size_bytes"], len(JPEG_BYTES))
        self.assertEqual(
            created["sha256_checksum"],
            hashlib.sha256(JPEG_BYTES).hexdigest(),
        )
        self.assertTrue(
            created["storage_key"].startswith(
                f"applications/{self.application_id}/photo/"
            )
        )
        self.assertTrue(created["storage_key"].endswith(".jpg"))
        self.assertNotIn("evil-name", created["storage_key"])

        list_resp = self.client.get(f"/api/v1/applications/{self.application_id}/media")
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(list_resp.headers.get("cache-control"), "no-store")
        body = list_resp.json()
        self.assertEqual(body["total"], 1)
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(body["items"][0]["expires_in_seconds"], 120)
        self.assertIn("?exp=120", body["items"][0]["signed_url"])
        self.assertEqual(self.storage.sign_calls, 1)

        del_resp = self.client.delete(
            f"/api/v1/applications/{self.application_id}/media/{created['id']}"
        )
        self.assertEqual(del_resp.status_code, 204)
        self.assertEqual(len(self.storage.objects), 0)

        del_again = self.client.delete(
            f"/api/v1/applications/{self.application_id}/media/{created['id']}"
        )
        self.assertEqual(del_again.status_code, 404)

    def test_staff_can_access_other_application(self):
        app.dependency_overrides[get_current_principal] = lambda: AuthPrincipal(
            user_id=uuid4(),
            role="staff",
        )
        response = self.client.get(
            f"/api/v1/applications/{self.other_application_id}/media"
        )
        self.assertEqual(response.status_code, 200)

    def test_rejects_spoofed_magic_bytes_with_415(self):
        response = self.client.post(
            f"/api/v1/applications/{self.application_id}/media",
            data={"kind": "photo"},
            files={"file": ("fake.jpg", b"not actually a jpeg file", "image/jpeg")},
        )
        self.assertEqual(response.status_code, 415)
        self.assertEqual(len(self.storage.objects), 0)

    def test_rejects_oversized_file_with_413(self):
        oversized = JPEG_BYTES + (b"\x00" * 2048)
        response = self.client.post(
            f"/api/v1/applications/{self.application_id}/media",
            data={"kind": "photo"},
            files={"file": ("big.jpg", oversized, "image/jpeg")},
        )
        self.assertEqual(response.status_code, 413)
        self.assertEqual(len(self.storage.objects), 0)

    def test_rejects_empty_file_with_422(self):
        response = self.client.post(
            f"/api/v1/applications/{self.application_id}/media",
            data={"kind": "photo"},
            files={"file": ("empty.jpg", b"", "image/jpeg")},
        )
        self.assertEqual(response.status_code, 422)

    def test_orphan_object_cleanup_when_db_finalize_fails(self):
        self.repo.fail_on_finalize = True
        response = self.client.post(
            f"/api/v1/applications/{self.application_id}/media",
            data={"kind": "photo"},
            files={"file": ("ok.jpg", JPEG_BYTES, "image/jpeg")},
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(len(self.storage.objects), 0)
        self.assertEqual(len(self.storage.deleted_keys), 1)

    def test_marks_record_deleted_when_storage_upload_fails(self):
        self.storage.fail_on_upload = True
        response = self.client.post(
            f"/api/v1/applications/{self.application_id}/media",
            data={"kind": "photo"},
            files={"file": ("ok.jpg", JPEG_BYTES, "image/jpeg")},
        )
        self.assertEqual(response.status_code, 502)
        self.assertEqual(len(self.repo.records), 1)
        record = next(iter(self.repo.records.values()))
        self.assertEqual(record.status, MediaStatus.DELETED.value)

    def test_list_media_returns_502_when_signing_fails(self):
        self.storage.fail_on_sign = True
        response = self.client.get(f"/api/v1/applications/{self.application_id}/media")
        self.assertEqual(response.status_code, 502)
