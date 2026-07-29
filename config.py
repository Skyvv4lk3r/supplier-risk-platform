"""Application configuration for SupplyGuard AI."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Final


BASE_DIR: Final[Path] = Path(__file__).resolve().parent
INSTANCE_DIR: Final[Path] = BASE_DIR / "instance"
DEFAULT_DATABASE_PATH: Final[Path] = INSTANCE_DIR / "supplyguard.db"


class BaseConfig:
    """Configuration shared across all application environments."""

    APP_NAME = "SupplyGuard AI"

    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "development-only-secret-key-change-before-production",
    )

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{DEFAULT_DATABASE_PATH.as_posix()}",
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    JSON_SORT_KEYS = False

    SYNTHETIC_DATA_NOTICE = (
        "This application uses synthetic supplier and purchase-order data "
        "created for project demonstration."
    )


class DevelopmentConfig(BaseConfig):
    """Local development configuration."""

    DEBUG = True
    TESTING = False


class TestingConfig(BaseConfig):
    """Configuration used by automated tests."""

    DEBUG = False
    TESTING = True

    # Tests must not access the production SQLite database.
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


class ProductionConfig(BaseConfig):
    """Configuration suitable for deployment packaging."""

    DEBUG = False
    TESTING = False


CONFIGURATIONS: Final[dict[str, type[BaseConfig]]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}