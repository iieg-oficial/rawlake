from __future__ import annotations

from rawlake.core.config import config
from rawlake.core.exceptions import ConfigurationError
from rawlake.storage.base import StorageBackend
from rawlake.storage.local import LocalStorageBackend
from rawlake.storage.s3 import S3StorageBackend


def get_storage_backend() -> StorageBackend:
    """Build the backend named by ``RAWLAKE_STORAGE_BACKEND``."""
    name = config.RAWLAKE_STORAGE_BACKEND
    if name == "local":
        return LocalStorageBackend()
    if name == "s3":
        # Without an endpoint boto3 targets AWS; without keys it picks up any
        # ambient credentials (AWS_*, ~/.aws, instance role). Fail instead.
        # The bucket defaults to "rawlake" and only fails if set blank.
        required = (
            "RAWLAKE_S3_ENDPOINT",
            "RAWLAKE_S3_BUCKET",
            "RAWLAKE_S3_ACCESS_KEY",
            "RAWLAKE_S3_SECRET_KEY",
        )
        missing = [key for key in required if not (getattr(config, key) or "").strip()]
        if missing:
            raise ConfigurationError(f"RAWLAKE_STORAGE_BACKEND=s3 requires: {', '.join(missing)}")
        return S3StorageBackend(
            bucket=config.RAWLAKE_S3_BUCKET,
            endpoint_url=config.RAWLAKE_S3_ENDPOINT,
            access_key=config.RAWLAKE_S3_ACCESS_KEY,
            secret_key=config.RAWLAKE_S3_SECRET_KEY,
        )
    raise ConfigurationError(
        f"Unknown RAWLAKE_STORAGE_BACKEND: {name!r} (expected 'local' or 's3')"
    )
