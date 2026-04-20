from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BASE_DIR / ".env"

# Load environment variables from the repo root.
load_dotenv(ENV_FILE)


@dataclass(frozen=True)
class Settings:
    """Central application settings loaded from environment variables."""

    app_env: str
    db_path: Path
    default_benchmark: str
    secondary_benchmark: str
    fred_api_key: str | None

    @property
    def db_path_absolute(self) -> Path:
        """Return the absolute path to the SQLite database."""
        if self.db_path.is_absolute():
            return self.db_path
        return BASE_DIR / self.db_path


def load_settings() -> Settings:
    """Load settings from environment variables with safe defaults."""
    return Settings(
        app_env=os.getenv("APP_ENV", "local").strip(),
        db_path=Path(os.getenv("DB_PATH", "data/app.db").strip()),
        default_benchmark=os.getenv("DEFAULT_BENCHMARK", "SPY").strip().upper(),
        secondary_benchmark=os.getenv("SECONDARY_BENCHMARK", "QQQ").strip().upper(),
        fred_api_key=os.getenv("FRED_API_KEY", "").strip() or None,
    )


settings = load_settings()