from __future__ import annotations

import sqlite3
from pathlib import Path

from app.config import settings
from app.storage import SCHEMA_SQL


def initialize_database(db_path: Path) -> None:
    """Create the SQLite database and apply the canonical schema."""
    db_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(db_path)
    try:
        connection.executescript(SCHEMA_SQL)
        connection.commit()
    finally:
        connection.close()


def main() -> None:
    db_path = settings.db_path_absolute
    initialize_database(db_path)
    print(f"Database initialized successfully at: {db_path}")


if __name__ == "__main__":
    main()
    