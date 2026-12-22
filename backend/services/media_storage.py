from pathlib import Path
from typing import BinaryIO, Protocol

from supabase import Client


class MediaStorageProtocol(Protocol):
    """Abstract interface for private object storage used by candidate media."""

    bucket_name: str

    def upload_file(
        self,
        object_key: str,
        file_source: BinaryIO | Path | str,
        *,
        content_type: str,
    ) -> None:
        ...

    def delete_object(self, object_key: str) -> None:
        ...

    def create_signed_urls(
        self,
        object_keys: list[str],
        *,
        expires_in: int,
    ) -> dict[str, str]:
        ...


class SupabaseMediaStorage:
    """Private Supabase Storage adapter implementing ``MediaStorageProtocol``."""

    def __init__(self, client: Client, bucket_name: str):
        self._client = client
        self.bucket_name = bucket_name

    def upload_file(
        self,
        object_key: str,
        file_source: BinaryIO | Path | str,
        *,
        content_type: str,
    ) -> None:
        file_options = {
            "content-type": content_type,
            "upsert": "false",
        }
        bucket = self._client.storage.from_(self.bucket_name)
        if isinstance(file_source, (str, Path)):
            # Pass the filesystem path so storage3/httpx can stream from disk
            # instead of buffering up to 80 MiB into memory.
            bucket.upload(
                path=object_key,
                file=str(file_source),
                file_options=file_options,
            )
            return

        file_source.seek(0)
        bucket.upload(
            path=object_key,
            file=file_source,
            file_options=file_options,
        )

    def delete_object(self, object_key: str) -> None:
        self._client.storage.from_(self.bucket_name).remove([object_key])

    def create_signed_urls(
        self,
        object_keys: list[str],
        *,
        expires_in: int,
    ) -> dict[str, str]:
        if not object_keys:
            return {}
        response = self._client.storage.from_(self.bucket_name).create_signed_urls(
            paths=object_keys,
            expires_in=expires_in,
        )
        signed_map: dict[str, str] = {}
        for entry in response or []:
            path = entry.get("path")
            signed_url = entry.get("signedURL") or entry.get("signedUrl")
            if path and signed_url:
                signed_map[str(path)] = str(signed_url)
        return signed_map
