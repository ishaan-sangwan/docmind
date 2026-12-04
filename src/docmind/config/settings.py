from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    BACKEND_BASE_URL: str | None = Field(default=None)


settings = Settings()
