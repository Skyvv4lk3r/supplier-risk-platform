"""Flask extension instances used by SupplyGuard AI."""

from __future__ import annotations

import sqlite3
from typing import Any

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine


db = SQLAlchemy()


@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(
    database_connection: Any,
    connection_record: Any,
) -> None:
    """
    Enable foreign-key enforcement for SQLite connections.

    SQLite does not enforce foreign-key constraints unless the
    ``foreign_keys`` pragma is enabled for each connection.
    """
    del connection_record

    if not isinstance(
        database_connection,
        sqlite3.Connection,
    ):
        return

    cursor = database_connection.cursor()

    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()