"""Application configuration objects, selected via the FLASK_ENV / APP_SETTINGS."""
import os
from datetime import timedelta


class BaseConfig:
    """Settings shared across every environment."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "change-me-in-production")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", SECRET_KEY)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        minutes=int(os.environ.get("JWT_ACCESS_MINUTES", "30"))
    )
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(
        days=int(os.environ.get("JWT_REFRESH_DAYS", "30"))
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_SORT_KEYS = False
    # Max CSV upload size: 5 MB.
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "postgresql://finance:finance@localhost:5432/finance"
    )


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = True
    # In-memory SQLite keeps the test-suite hermetic and fast.
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "TEST_DATABASE_URL", "sqlite:///:memory:"
    )
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=30)
    # Hash with the minimum work factor so tests stay fast.
    BCRYPT_LOG_ROUNDS = 4


class ProductionConfig(BaseConfig):
    DEBUG = False

    @property
    def SQLALCHEMY_DATABASE_URI(self):  # noqa: N802
        url = os.environ.get("DATABASE_URL")
        if not url:
            raise RuntimeError("DATABASE_URL must be set in production")
        # Render/Heroku hand out legacy "postgres://" URIs that SQLAlchemy rejects.
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql://", 1)
        return url


_CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(name=None):
    """Resolve a config class from a name or the APP_SETTINGS env var."""
    name = name or os.environ.get("APP_SETTINGS", "development")
    return _CONFIG_MAP.get(name, DevelopmentConfig)
