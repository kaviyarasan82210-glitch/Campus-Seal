"""Secure environment-based application configuration."""

from functools import lru_cache
from pathlib import Path
import secrets

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# CampusSeal/backend/app/core/config.py -> project root is CampusSeal/
BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent

# Ephemeral fallback only used when running dev/tests without a .env SECRET_KEY.
_EPHEMERAL_DEV_SECRET = secrets.token_urlsafe(48)


class Settings(BaseSettings):
    """Application settings loaded from environment variables or root `.env`."""

    app_name: str = "CampusSeal"
    app_env: str = "development"
    debug: bool = True

    backend_host: str = "127.0.0.1"
    backend_port: int = 8000

    # Never hardcode real secrets here; supply SECRET_KEY via `.env` or environment.
    secret_key: str = ""
    access_token_expire_minutes: int = 480
    cookie_name: str = "campusseal_session"
    cookie_secure: bool = False

    # Public frontend base URL for CORS / links.
    frontend_base_url: str = "http://127.0.0.1:5173"

    database_url: str = f"sqlite:///{(PROJECT_ROOT / 'database' / 'campusseal.db').as_posix()}"
    upload_dir: Path = PROJECT_ROOT / "uploads"
    keys_dir: Path = PROJECT_ROOT / "keys"
    max_upload_size_mb: int = 10

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @field_validator("upload_dir", "keys_dir", mode="before")
    @classmethod
    def resolve_project_path(cls, value: str | Path) -> Path:
        path = Path(value)
        if not path.is_absolute():
            return (BACKEND_DIR / path).resolve()
        return path.resolve()

    @field_validator("database_url", mode="before")
    @classmethod
    def resolve_sqlite_url(cls, value: str) -> str:
        prefix = "sqlite:///"
        if isinstance(value, str) and value.startswith(prefix) and not value.startswith("sqlite:///:memory:"):
            raw_path = value[len(prefix) :]
            db_path = Path(raw_path)
            if not db_path.is_absolute():
                resolved = (BACKEND_DIR / db_path).resolve()
                return f"{prefix}{resolved.as_posix()}"
        return value

    @property
    def jwt_secret(self) -> str:
        if self.secret_key and not self.secret_key.startswith("CHANGE_ME"):
            return self.secret_key
        return _EPHEMERAL_DEV_SECRET

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    def ensure_runtime_directories(self) -> None:
        """Create required server-side folders if they do not yet exist."""
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.keys_dir.mkdir(parents=True, exist_ok=True)
        if self.database_url.startswith("sqlite:///") and ":memory:" not in self.database_url:
            db_file = Path(self.database_url.replace("sqlite:///", "", 1))
            db_file.parent.mkdir(parents=True, exist_ok=True)

    def validate_security_posture(self) -> None:
        """Prevent running outside development with an empty or placeholder secret."""
        is_placeholder = not self.secret_key or self.secret_key.startswith("CHANGE_ME")
        if self.app_env.lower() == "production" and is_placeholder:
            raise RuntimeError(
                "SECRET_KEY must be set to a strong random value in production."
            )


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    settings = Settings()
    settings.validate_security_posture()
    return settings
