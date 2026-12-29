"""Settings, read once from environment variables.

Locally they come from the .env file at the repository root. On Vercel they
come from the project's environment variables. Secrets never live in code.
"""
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_ENV_FILE, extra="ignore")

    database_url: str
    # Signs login tokens. A short secret can be guessed, so the app refuses to start with one.
    jwt_secret: str = Field(min_length=32)
    # Where the Next.js app is served from, for CORS.
    frontend_origin: str = "http://localhost:3000"
    token_minutes: int = 60 * 8
    # Shared with the Next.js server. Only a request carrying it may say which visitor it is acting for.
    # Empty means the header is ignored and the caller's own address is used.
    frontend_key: str = ""
    # Model providers. Empty means that provider is skipped.
    gemini_api_key: str = ""
    groq_api_key: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
