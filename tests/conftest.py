from __future__ import annotations

import re
import shutil
import tempfile
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest

from scripts.init_db import initialize_database


def _safe_test_name(node_name: str) -> str:
    """Convert a pytest node name into a short, filesystem-safe directory name."""
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", node_name).strip("_")[:40] or "test"


@pytest.fixture
def repo_tmp_path(request: pytest.FixtureRequest) -> Iterator[Path]:
    """Provide a repo-local temporary directory for tests."""
    base_dir = Path(tempfile.gettempdir()) / "finance_mvp_test_tmp"
    base_dir.mkdir(parents=True, exist_ok=True)

    temp_dir = base_dir / f"{_safe_test_name(request.node.name)}_{uuid4().hex[:8]}"
    temp_dir.mkdir(parents=True, exist_ok=False)

    try:
        yield temp_dir
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def initialized_db_path(repo_tmp_path: Path) -> Path:
    """Create and initialize a file-based SQLite test database."""
    db_path = repo_tmp_path / "test_app.db"
    initialize_database(db_path)
    return db_path
