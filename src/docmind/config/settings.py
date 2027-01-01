from enum import StrEnum

from pydantic import Field, SecretStr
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
    JWT_EXPIRE_MINUTES: int = Field(default=60)
    REDIS_URL: str = Field(default="")
    CACHING_SERVICE: str = Field(default="null")
    LOG_LEVEL: str = Field(default="info")
    MESSAGE_QUEUE_SERVICE: str = Field(default="")
    RABBIT_MQ_URL: str = Field(default="")
    MINIMAX_API_KEY: SecretStr = Field(default=SecretStr(""))
    MINIMAX_GROUP_ID: str = Field(default="")
    GOOGLE_API_KEY: SecretStr = Field(default=SecretStr(""))
    # Changing this requires re-ingesting files: vectors from different models
    # are not comparable.
    EMBEDDER_TYPE: str = Field(default="huggingface")
    LANGFUSE_PUBLIC_KEY: str = Field(default="")
    LANGFUSE_SECRET_KEY: str = Field(default="")
    LANGFUSE_HOST: str = Field(default="http://localhost:3001")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
