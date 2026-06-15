from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "BerkRider Anime Sessions API"
    database_url: str = "sqlite:///./berkrider_anime.db"
    secret_key: str = "dev-secret"
    port: int = 8000
    api_username: str = "BerkRider"
    api_password: str = "api123"

    model_config = SettingsConfigDict(env_file=".env.example", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()

