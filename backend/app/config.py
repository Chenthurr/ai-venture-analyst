"""
Application configuration.

All secrets (DB credentials, JWT secret, OpenAI key) are read from environment
variables / a .env file. Nothing is ever hardcoded here.
"""
import secrets

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- Database ---
    database_url: str = "postgresql://postgres:postgres@db:5432/venture_analyst"

    # --- Auth ---
    jwt_secret: str = Field(default_factory=lambda: secrets.token_urlsafe(48))

    @field_validator("jwt_secret", mode="before")
    @classmethod
    def generate_secret_when_unset(cls, value):
        # Empty environment/.env values must not silently create an empty signing key.
        return value or secrets.token_urlsafe(48)

    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=60 * 24, gt=0, le=60 * 24 * 30)  # max 30 days

    # --- OpenAI ---
    # The user supplies their own key. We never bake a key into the image.
    openai_api_key: str = ""
    openai_chat_model: str = "gpt-4.1"
    openai_embedding_model: str = "text-embedding-3-small"

    # --- Uploads ---
    upload_dir: str = "uploads"
    max_upload_mb: int = Field(default=25, gt=0, le=100)

    # --- CORS ---
    frontend_origin: str = "http://localhost:3000"


settings = Settings()
