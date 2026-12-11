from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT = Path(__file__).parents[3]


class Config(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    DB_USER: str = Field(default="rawlake")
    DB_PASSWORD: str = Field(default="rawlake")
    DB_HOST: str = Field(default="localhost")
    DB_PORT: str = Field(default="5432")
    DB_NAME: str = Field(default="rawlake")
    LOG_LEVEL: str = Field(default="INFO")
    RAWLAKE_LOCAL_ROOT: str = Field(default=str(_REPO_ROOT / "data"))
    RAWLAKE_CONFIGS_DIR: str = Field(default=str(_REPO_ROOT / "configs"))
    RAWLAKE_STORAGE_BACKEND: str = Field(default="local")
    RAWLAKE_S3_ENDPOINT: str | None = Field(default=None)
    RAWLAKE_S3_BUCKET: str = Field(default="rawlake")
    RAWLAKE_S3_ACCESS_KEY: str | None = Field(default=None)
    RAWLAKE_S3_SECRET_KEY: str | None = Field(default=None)

    @property
    def database_url(self) -> str:
        return f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"


config = Config()
