from __future__ import annotations

import sqlite3
from pathlib import Path

from app.config import settings


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Return a SQLite connection with foreign keys enabled."""
    target_path = db_path or settings.db_path_absolute
    database = str(target_path)
    use_uri = isinstance(target_path, str) and target_path.startswith("file:")

    connection = sqlite3.connect(database, uri=use_uri)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON;")
    return connection
