"""Settings, read from environment variables or the .env file."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://localhost/lensledger"
    test_database_url: str = "postgresql+psycopg://localhost/lensledger_test"


settings = Settings()
