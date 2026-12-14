from enum import StrEnum

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class StorageServices(StrEnum):
    AWS = "aws"


class Settings(BaseSettings):
    BACKEND_BASE_URL: str | None = Field(default=None)
    POSTGRES_URL: str = Field(default="")
    TMEPORAL_ADDRESS: str = Field(default="")
    TEMPORAL_TASK_QUEUE: str = Field(default="")
    S3STORAGEURL: str | None = Field(default=None)
    AWS_ACCESS_KEY_ID: str | None = Field(default=None)
    AWS_SECRET_ACCESS_KEY: str | None = Field(default=None)
    AWS_REGION: str | None = Field(default=None)
    S3_BUCKET: str = Field(default="rag_store")

    STORAGE_SERVICE: StorageServices = Field(default=StorageServices.AWS)
    JWT_SECRET: str = Field(default="")
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
