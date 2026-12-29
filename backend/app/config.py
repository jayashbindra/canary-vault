"""Application configuration with zero-Docker SQLite and in-memory fallbacks."""

from __future__ import annotations

import base64
import hashlib
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Typed runtime configuration loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "CanaryVault API"
    app_version: str = "1.0.0"
    api_prefix: str = "/api/v1"

    # Defaults to local SQLite so no Docker container is required out of the box.
    # Supply postgresql+asyncpg://... to run against PostgreSQL.
    database_url: str = Field(
        default=f"sqlite+aiosqlite:///{(BACKEND_DIR / 'canaryvault.db').as_posix()}"
    )
    redis_url: str = ""

    jwt_secret: str = "canaryvault-dev-jwt-secret-change-in-production-2026"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24

    # Base64-encoded 32-byte key for AES-256-GCM encryption at rest.
    # If omitted, a deterministic dev key derived from jwt_secret is used so
    # seeded records stay readable across local restarts.
    crypto_master_key: str = ""

    enable_demo_mode: bool = True
    cors_origins: str = (
        "http://localhost:3000,http://127.0.0.1:3000,"
        "http://localhost:8080,http://127.0.0.1:8080"
    )
    webauthn_rp_id: str = "localhost"
    webauthn_rp_name: str = "CanaryVault"

    # Optional LLM hook for future semantic scam classification enrichment.
    llm_api_key: str = ""
    llm_provider: str = "openai_compatible"

    upload_dir: Path = BACKEND_DIR / "uploads"
    max_upload_bytes: int = 5 * 1024 * 1024  # 5 MB

    @property
    def db_backend(self) -> str:
        return "postgres" if self.database_url.startswith("postgresql") else "sqlite"

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        return origins or ["*"]

    @property
    def aes_key_bytes(self) -> bytes:
        if self.crypto_master_key:
            try:
                raw = base64.b64decode(self.crypto_master_key)
                if len(raw) == 32:
                    return raw
            except Exception:
                pass
        # Deterministic 32-byte dev fallback key derived from jwt_secret.
        return hashlib.sha256(f"canaryvault-aes:{self.jwt_secret}".encode("utf-8")).digest()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
