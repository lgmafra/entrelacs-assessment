from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://wellbeing:wellbeing@localhost:5432/wellbeing"
    # Local demonstration only. Compose sets the same value explicitly.
    jwt_secret: str = "local-demo-only-not-a-secret"
    jwt_ttl_seconds: int = 60 * 60 * 12
    cookie_name: str = "session"
    # The demo is served over HTTP. Secure cookies would be dropped by the browser.
    cookie_secure: bool = False
    cors_origins: str = "http://localhost:5173,http://localhost:8080"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
