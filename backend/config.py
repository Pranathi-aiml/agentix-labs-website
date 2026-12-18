"""Application configuration for the AGENTIX LABS Flask backend."""

import os
from pathlib import Path
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
INSTANCE_DIR = BACKEND_DIR / "instance"
UPLOAD_DIR = PROJECT_ROOT / "images" / "uploads"

# Load .env from project root first, then backend/.env (backend/.env takes precedence)
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(BACKEND_DIR / ".env", override=True)


def _normalize_db_url(raw_url):
    """Normalize postgres:// URIs for SQLAlchemy 2.x and use pg8000 if installed."""
    url = (raw_url or "").strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        try:
            import psycopg  # noqa: F401
        except ImportError:
            try:
                import psycopg2  # noqa: F401
            except ImportError:
                try:
                    import pg8000  # noqa: F401
                    url = "postgresql+pg8000://" + url[len("postgresql://"):]
                except ImportError:
                    pass
    return url


class Config:
    """Base Flask and SQLAlchemy configuration."""

    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-only-change-this-secret-key"
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024  # 4 MB upload limit

    SUPABASE_URL = (os.environ.get("SUPABASE_URL") or "").strip()
    SUPABASE_ANON_KEY = (
        os.environ.get("SUPABASE_ANON_KEY")
        or os.environ.get("SUPABASE_KEY")
        or ""
    ).strip()
    SUPABASE_SERVICE_ROLE_KEY = (os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or "").strip()
    RAW_DATABASE_URL = _normalize_db_url(
        os.environ.get("DATABASE_URL") or os.environ.get("SUPABASE_DB_URL")
    )

    SQLALCHEMY_DATABASE_URI = (
        RAW_DATABASE_URL
        or f"sqlite:///{(INSTANCE_DIR / 'agentix_labs.db').as_posix()}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    _is_prod = (
        os.environ.get("RENDER", "").lower() == "true"
        or os.environ.get("FLASK_ENV", "").lower() == "production"
    )
    _cookie_override = os.environ.get("SESSION_COOKIE_SECURE")
    SESSION_COOKIE_SECURE = (
        _cookie_override.lower() == "true"
        if _cookie_override is not None
        else _is_prod
    )

    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "ChangeMe123!")

    ALLOWED_SERVICES = (
        "website",
        "landing",
        "ai",
        "marketing",
        "automation",
        "other",
    )
    ALLOWED_ENQUIRY_STATUSES = (
        "new",
        "in_progress",
        "contacted",
        "resolved",
        "archived",
    )
    ALLOWED_PROJECT_STATUSES = (
        "demonstration",
        "in_progress",
        "completed",
    )
    ALLOWED_IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".svg")
