from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    BACKEND_BASE_URL: str | None = Field(default=None)


settings = Settings()
