from __future__ import annotations

import json
from datetime import datetime

import boto3
import pytest
from boto3.exceptions import S3UploadFailedError
from moto import mock_aws

from rawlake.core.config import Config
from rawlake.core.exceptions import ConfigurationError, StorageError
from rawlake.metadata.models import IngestionMode, TriggerType
from rawlake.services.ingestion_service import IngestionService
from rawlake.storage import factory
from rawlake.storage.local import LocalStorageBackend
from rawlake.storage.s3 import S3StorageBackend

BUCKET = "rawlake"


@pytest.fixture
def s3():
    with mock_aws():
        client = boto3.client("s3", region_name="us-east-1")
        client.create_bucket(Bucket=BUCKET)
        yield client


@pytest.fixture
def backend(s3) -> S3StorageBackend:
    return S3StorageBackend(bucket=BUCKET, client=s3)


def _body(s3, key: str) -> bytes:
    return s3.get_object(Bucket=BUCKET, Key=key)["Body"].read()


class TestS3Store:
    def test_uploads_file(self, backend, s3, tmp_path):
        src = tmp_path / "a.csv"
        src.write_text("hello")

        backend.store(str(src), "dataset=x/periodo=2026/version=T/a.csv")

        assert _body(s3, "dataset=x/periodo=2026/version=T/a.csv") == b"hello"

    def test_refuses_overwrite(self, backend, tmp_path):
        src = tmp_path / "a.csv"
        src.write_text("hello")
        backend.store(str(src), "k/a.csv")

        with pytest.raises(StorageError, match="already exists"):
            backend.store(str(src), "k/a.csv")

    def test_missing_bucket_raises_storage_error(self, s3, tmp_path):
        src = tmp_path / "a.csv"
        src.write_text("hello")
        backend = S3StorageBackend(bucket="missing", client=s3)

        with pytest.raises(StorageError):
            backend.store(str(src), "k/a.csv")

    def test_upload_failure_raises_storage_error(self, s3, tmp_path, monkeypatch):
        src = tmp_path / "a.csv"
        src.write_text("hello")

        def deny(*_args, **_kwargs):
            raise S3UploadFailedError("Access Denied")

        monkeypatch.setattr(s3, "upload_file", deny)
        backend = S3StorageBackend(bucket=BUCKET, client=s3)

        with pytest.raises(StorageError, match="Upload failed"):
            backend.store(str(src), "k/a.csv")


class TestS3Exists:
    def test_false_when_missing(self, backend):
        assert backend.exists("nope.csv") is False

    def test_true_after_write(self, backend):
        backend.write_text("k/meta.json", "{}")
        assert backend.exists("k/meta.json") is True


class TestS3VersionPath:
    def test_key_starts_at_dataset_and_ignores_root(self, backend):
        key = backend.generate_version_path(
            root="/mnt/datalake",
            dataset_key="defunciones_inegi",
            period_label="2024",
            version_timestamp=datetime(2026, 12, 1, 18, 0, 41),
            nombre_archivo="defunciones_2024.zip",
        )
        assert key == (
            "dataset=defunciones_inegi/periodo=2024/"
            "version=2026-12-01T18-00-41/defunciones_2024.zip"
        )

    def test_backend_name(self, backend):
        assert backend.get_backend_name() == "s3"


class TestSidecarThroughBackend:
    def test_metadata_sidecar_lands_in_bucket(self, backend, s3):
        IngestionService(storage_backend=backend)._write_metadata_json(
            storage_path="dataset=x/periodo=2026/version=T/a.csv",
            dataset_key="x",
            period_label="2026",
            nombre_archivo="a.csv",
            file_size_bytes=5,
            hash_sha256="a" * 64,
            ingestion_mode=IngestionMode.AUTOMATED,
            trigger_type=TriggerType.MANUAL_CLI,
            source_url=None,
            uploaded_by="tester",
        )

        data = json.loads(_body(s3, "dataset=x/periodo=2026/version=T/a.csv.metadata.json"))
        assert data["hash_sha256"] == "a" * 64
        assert data["storage_path"] == "dataset=x/periodo=2026/version=T/a.csv"


class TestFactory:
    def test_default_is_local(self, monkeypatch):
        monkeypatch.setattr(factory.config, "RAWLAKE_STORAGE_BACKEND", "local")
        assert isinstance(factory.get_storage_backend(), LocalStorageBackend)

    def test_s3(self, monkeypatch):
        self._s3_config(monkeypatch)
        assert isinstance(factory.get_storage_backend(), S3StorageBackend)

    @pytest.mark.parametrize(
        "missing",
        [
            "RAWLAKE_S3_ENDPOINT",
            "RAWLAKE_S3_BUCKET",
            "RAWLAKE_S3_ACCESS_KEY",
            "RAWLAKE_S3_SECRET_KEY",
        ],
    )
    def test_s3_requires_setting(self, monkeypatch, missing):
        self._s3_config(monkeypatch)
        monkeypatch.setattr(factory.config, missing, None)

        with pytest.raises(ConfigurationError, match=missing):
            factory.get_storage_backend()

    def test_s3_empty_value_counts_as_missing(self, monkeypatch):
        self._s3_config(monkeypatch)
        monkeypatch.setattr(factory.config, "RAWLAKE_S3_BUCKET", "")

        with pytest.raises(ConfigurationError, match="RAWLAKE_S3_BUCKET"):
            factory.get_storage_backend()

    @pytest.mark.parametrize(
        "setting",
        [
            "RAWLAKE_S3_ENDPOINT",
            "RAWLAKE_S3_BUCKET",
            "RAWLAKE_S3_ACCESS_KEY",
            "RAWLAKE_S3_SECRET_KEY",
        ],
    )
    def test_s3_whitespace_value_counts_as_missing(self, monkeypatch, setting):
        self._s3_config(monkeypatch)
        monkeypatch.setattr(factory.config, setting, "   ")

        with pytest.raises(ConfigurationError, match=setting):
            factory.get_storage_backend()

    def test_bucket_defaults_to_rawlake_when_unset(self, monkeypatch):
        monkeypatch.delenv("RAWLAKE_S3_BUCKET", raising=False)

        assert Config(_env_file=None).RAWLAKE_S3_BUCKET == "rawlake"

    def test_error_names_settings_not_values(self, monkeypatch):
        self._s3_config(monkeypatch)
        monkeypatch.setattr(factory.config, "RAWLAKE_S3_ENDPOINT", None)

        with pytest.raises(ConfigurationError) as exc:
            factory.get_storage_backend()
        assert "test-secret" not in str(exc.value)

    @staticmethod
    def _s3_config(monkeypatch):
        monkeypatch.setattr(factory.config, "RAWLAKE_STORAGE_BACKEND", "s3")
        monkeypatch.setattr(factory.config, "RAWLAKE_S3_ENDPOINT", "http://localhost:8333")
        monkeypatch.setattr(factory.config, "RAWLAKE_S3_BUCKET", "rawlake")
        monkeypatch.setattr(factory.config, "RAWLAKE_S3_ACCESS_KEY", "test-key")
        monkeypatch.setattr(factory.config, "RAWLAKE_S3_SECRET_KEY", "test-secret")

    def test_unknown_raises(self, monkeypatch):
        monkeypatch.setattr(factory.config, "RAWLAKE_STORAGE_BACKEND", "ftp")
        with pytest.raises(ConfigurationError):
            factory.get_storage_backend()
