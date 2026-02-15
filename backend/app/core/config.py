from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import AnyUrl, Field


class Settings(BaseSettings):
    """Глобальная конфигурация приложения."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "WMS Lite"
    ENV: str = Field(default="dev")

    DATABASE_URL: str = Field(
        default="postgresql+psycopg2://postgres:postgres@localhost:5432/wms_lite"
    )

    SECRET_KEY: str = Field(default="CHANGE_ME_PLEASE")
    ALGORITHM: str = Field(default="HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=60)

    CORS_ORIGINS: str = Field(default="*")  # Можно: "http://localhost:3000,http://127.0.0.1:5500"
    
    FIRST_ADMIN_EMAIL: str = Field(default="admin@local")
    FIRST_ADMIN_PASSWORD: str = Field(default="admin123")

    AUTO_CREATE_DB: bool = Field(default=True)


settings = Settings()
