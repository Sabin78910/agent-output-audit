"""Application settings, read from environment variables or backend/.env."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # No defaults: the app stops at startup if either value is missing.
    database_url: str
    jwt_secret: str  # Signs login tokens, so it must stay private.


settings = Settings()
