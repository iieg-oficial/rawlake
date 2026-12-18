from __future__ import annotations

from datetime import datetime
from typing import Any

import boto3
from boto3.exceptions import S3UploadFailedError
from botocore.exceptions import BotoCoreError, ClientError

from rawlake.core.exceptions import StorageError
from rawlake.storage.base import StorageBackend, build_version_path

_NOT_FOUND = {"404", "NoSuchKey", "NotFound"}


class S3StorageBackend(StorageBackend):
    """Store files in an S3-compatible bucket (e.g. SeaweedFS).

    Keys live at the bucket root (``dataset=…/periodo=…/…``): the ``root``
    passed to ``generate_version_path`` is ignored.
    """

    def __init__(
        self,
        bucket: str,
        endpoint_url: str | None = None,
        access_key: str | None = None,
        secret_key: str | None = None,
        region_name: str = "us-east-1",
        client: Any | None = None,
    ):
        self._bucket = bucket
        self._client = client or boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region_name,
        )

    def store(self, source_path: str, destination_path: str) -> None:
        # shortcut: check-then-put is not atomic; keys carry a timestamp,
        # so collisions need two runs in the same second for the same file.
        if self.exists(destination_path):
            raise StorageError(
                f"Destination already exists: s3://{self._bucket}/{destination_path}. "
                "Refusing to overwrite."
            )
        try:
            self._client.upload_file(source_path, self._bucket, destination_path)
        except (BotoCoreError, ClientError, S3UploadFailedError) as exc:
            raise StorageError(f"Upload failed for {destination_path}: {exc}") from exc

    def write_text(self, path: str, text: str) -> None:
        try:
            self._client.put_object(Bucket=self._bucket, Key=path, Body=text.encode("utf-8"))
        except (BotoCoreError, ClientError) as exc:
            raise StorageError(f"Write failed for {path}: {exc}") from exc

    def exists(self, path: str) -> bool:
        try:
            self._client.head_object(Bucket=self._bucket, Key=path)
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in _NOT_FOUND:
                return False
            raise StorageError(f"Cannot check {path}: {exc}") from exc
        except BotoCoreError as exc:
            raise StorageError(f"Cannot check {path}: {exc}") from exc
        return True

    def generate_version_path(
        self,
        root: str,
        dataset_key: str,
        period_label: str,
        version_timestamp: datetime,
        nombre_archivo: str,
    ) -> str:
        return build_version_path(
            root="",
            dataset_key=dataset_key,
            period_label=period_label,
            version_timestamp=version_timestamp,
            nombre_archivo=nombre_archivo,
        ).lstrip("/")

    def get_backend_name(self) -> str:
        return "s3"
