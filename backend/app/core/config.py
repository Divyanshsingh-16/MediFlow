from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "MediFlow"
    api_v1_prefix: str = "/api/v1"
    environment: str = "development"
    debug: bool = False

    secret_key: str = "dev-only-secret-change-me-please-use-32-bytes"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    refresh_token_days: int = 14
    password_reset_minutes: int = 30

    database_url: str = "postgresql+psycopg2://mediflow:mediflow@localhost:5432/mediflow"
    redis_url: str = "redis://localhost:6379/0"

    cors_origins: str = "http://localhost:4200,http://localhost:8080"
    storage_dir: str = "./storage"
    max_upload_mb: int = 10
    download_url_ttl_minutes: int = 5

    default_currency: str = "INR"
    default_timezone: str = "Asia/Kolkata"

    login_max_attempts: int = 5
    login_lockout_minutes: int = 15

    cookie_secure: bool = False
    auth_rate_limit_per_minute: int = 60
    seed_demo_data: bool = False

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
