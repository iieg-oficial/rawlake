from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT = Path(__file__).parents[3]


def _repo_env_file(root: Path) -> Path | None:
    """The repo .env in a source checkout; None for an installed package."""
    return root / ".env" if (root / "src" / "rawlake").is_dir() else None


class Config(BaseSettings):
    model_config = SettingsConfigDict(
        # Never the cwd .env: a project importing rawlake keeps its own.
        env_file=_repo_env_file(_REPO_ROOT),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    RAWLAKE_DB_USER: str = Field(default="rawlake")
    RAWLAKE_DB_PASSWORD: str = Field(default="rawlake")
    RAWLAKE_DB_HOST: str = Field(default="localhost")
    RAWLAKE_DB_PORT: str = Field(default="5432")
    RAWLAKE_DB_NAME: str = Field(default="rawlake")
    RAWLAKE_LOG_LEVEL: str = Field(default="INFO")
    RAWLAKE_LOCAL_ROOT: str = Field(default=str(_REPO_ROOT / "data"))
    RAWLAKE_CONFIGS_DIR: str = Field(default=str(_REPO_ROOT / "configs"))
    RAWLAKE_STORAGE_BACKEND: str = Field(default="local")
    RAWLAKE_S3_ENDPOINT: str | None = Field(default=None)
    RAWLAKE_S3_BUCKET: str = Field(default="rawlake")
    RAWLAKE_S3_ACCESS_KEY: str | None = Field(default=None)
    RAWLAKE_S3_SECRET_KEY: str | None = Field(default=None)

    @property
    def database_url(self) -> str:
        return (
            f"postgresql://{self.RAWLAKE_DB_USER}:{self.RAWLAKE_DB_PASSWORD}"
            f"@{self.RAWLAKE_DB_HOST}:{self.RAWLAKE_DB_PORT}/{self.RAWLAKE_DB_NAME}"
        )


config = Config()
