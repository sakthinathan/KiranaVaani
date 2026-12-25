import os
from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    sarvam_api_key: str = os.getenv("SARVAM_API_KEY", "")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./kiranavaani.db")
    app_env: str = os.getenv("APP_ENV", "development")
    cors_origins: str = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    sarvam_timeout_seconds: int = int(os.getenv("SARVAM_TIMEOUT_SECONDS", "90"))
    sarvam_default_dict_id: str = os.getenv("SARVAM_DEFAULT_DICT_ID", "")
    auth_secret_key: str = os.getenv("AUTH_SECRET_KEY", "dev-only-kiranavaani-secret-change-in-prod")
    auth_enforced: bool = os.getenv("AUTH_ENFORCED", "false").lower() in ("1", "true", "yes")

    @property
    def sqlite_path(self) -> str:
        url = self.database_url
        if url.startswith("sqlite:///"):
            return url.replace("sqlite:///", "", 1)
        return url

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def has_sarvam_key(self) -> bool:
        key = (self.sarvam_api_key or "").strip()
        return bool(key) and key != "your_sarvam_api_key_here"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
