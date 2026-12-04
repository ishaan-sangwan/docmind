from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    BACKEND_BASE_URL: str | None = Field(default=None)
    POSTGRES_URL: str = Field(default="")
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
