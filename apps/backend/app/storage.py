"""S3-compatible object storage abstraction (OPS-024).

The point of this module is *portability*: the free-tier stack stores blobs
(Phase-3 raw scraped content, exports, backups) on **Cloudflare R2**, and the
eventual AWS stack stores them on **S3**. Both speak the S3 API, so switching is
a configuration change — not a code change:

    R2:  STORAGE_ENDPOINT_URL=https://<accountid>.r2.cloudflarestorage.com
    S3:  STORAGE_ENDPOINT_URL=            # empty -> boto3's default AWS endpoint
    MinIO (local): STORAGE_ENDPOINT_URL=http://localhost:9000

Nothing in the app hardcodes an AWS endpoint; the guardrail in
`scripts/check-portability.sh` enforces that boto3 is only ever touched here.

`boto3` is an optional dependency (`pip install -e ".[storage]"`) and is imported
lazily, so the core game API has zero object-storage dependency until something
actually needs a bucket. There is no consumer in Phase 0 — this is the seam the
pipeline (PIPE-002) and backup/export features plug into later.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import BinaryIO, Protocol

from .config import get_settings


class ObjectStorage(Protocol):
    """Minimal blob interface. Implement this to back a different provider."""

    def put(self, key: str, data: bytes | BinaryIO, content_type: str | None = ...) -> str: ...
    def get(self, key: str) -> bytes: ...
    def exists(self, key: str) -> bool: ...
    def delete(self, key: str) -> None: ...
    def presigned_url(self, key: str, expires_in: int = ...) -> str: ...


@dataclass(frozen=True)
class S3CompatibleStorage:
    """S3-API storage that works against S3, R2, or MinIO by endpoint alone.

    Construct via :func:`get_storage`, which reads 12-factor env config.
    """

    bucket: str
    endpoint_url: str | None
    region: str
    access_key_id: str
    secret_access_key: str

    def _client(self):
        try:
            import boto3  # lazy: only needed when storage is actually used
        except ModuleNotFoundError as exc:  # pragma: no cover - import guard
            raise RuntimeError(
                "Object storage requested but boto3 is not installed. "
                'Install the storage extra:  pip install -e ".[storage]"'
            ) from exc

        return boto3.client(
            "s3",
            endpoint_url=self.endpoint_url or None,  # None -> AWS default (S3)
            region_name=self.region,
            aws_access_key_id=self.access_key_id or None,
            aws_secret_access_key=self.secret_access_key or None,
        )

    def put(self, key: str, data: bytes | BinaryIO, content_type: str | None = None) -> str:
        extra = {"ContentType": content_type} if content_type else {}
        body = data if isinstance(data, bytes | bytearray) else data.read()
        self._client().put_object(Bucket=self.bucket, Key=key, Body=body, **extra)
        return key

    def get(self, key: str) -> bytes:
        resp = self._client().get_object(Bucket=self.bucket, Key=key)
        return resp["Body"].read()

    def exists(self, key: str) -> bool:
        client = self._client()
        try:
            client.head_object(Bucket=self.bucket, Key=key)
            return True
        except client.exceptions.ClientError:
            return False

    def delete(self, key: str) -> None:
        self._client().delete_object(Bucket=self.bucket, Key=key)

    def presigned_url(self, key: str, expires_in: int = 3600) -> str:
        return self._client().generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": key},
            ExpiresIn=expires_in,
        )


def get_storage() -> S3CompatibleStorage:
    """Build the configured storage client from env (12-factor).

    Raises if no bucket is configured, so misconfiguration fails loudly at the
    call site rather than silently no-op'ing.
    """
    s = get_settings()
    if not s.storage_bucket:
        raise RuntimeError(
            "Object storage is not configured. Set STORAGE_BUCKET (and "
            "STORAGE_ENDPOINT_URL for R2/MinIO) — see app/storage.py."
        )
    return S3CompatibleStorage(
        bucket=s.storage_bucket,
        endpoint_url=s.storage_endpoint_url or None,
        region=s.storage_region,
        access_key_id=s.storage_access_key_id,
        secret_access_key=s.storage_secret_access_key,
    )
