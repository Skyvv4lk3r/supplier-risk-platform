"""SupplyGuard AI Flask application factory."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from flask import Flask

from app.extensions import db
from config import CONFIGURATIONS


def create_app(config_name: str | None = None) -> Flask:
    """
    Create and configure the SupplyGuard AI Flask application.

    Args:
        config_name:
            Configuration name such as ``development``, ``testing``,
            or ``production``. When omitted, the FLASK_CONFIG environment
            variable is used and defaults to ``development``.

    Returns:
        A configured Flask application instance.

    Raises:
        ValueError:
            If an unsupported configuration name is supplied.
    """
    app = Flask(
        __name__,
        instance_relative_config=True,
    )

    selected_config = (
        config_name
        or os.getenv("FLASK_CONFIG", "development")
    ).lower()

    config_class = CONFIGURATIONS.get(selected_config)

    if config_class is None:
        available_configurations = ", ".join(CONFIGURATIONS)
        raise ValueError(
            f"Unknown configuration '{selected_config}'. "
            f"Available configurations: {available_configurations}."
        )

    app.config.from_object(config_class)

    # Flask does not always create the instance directory automatically.
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    db.init_app(app)

    from app.routes import main_blueprint

    app.register_blueprint(main_blueprint)

    configure_logging(app)

    app.logger.info(
        "SupplyGuard AI application created with '%s' configuration.",
        selected_config,
    )

    return app


def configure_logging(app: Flask) -> None:
    """
    Configure basic application logging.

    A more advanced rotating-file logging configuration can be introduced
    later only when necessary.
    """
    log_level = logging.DEBUG if app.debug else logging.INFO

    logging.basicConfig(
        level=log_level,
        format=(
            "%(asctime)s | %(levelname)s | "
            "%(name)s | %(message)s"
        ),
    )