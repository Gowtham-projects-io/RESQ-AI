"""Pytest configuration creating an isolated temporary database and upload/output dirs per test session."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Provide a FastAPI TestClient wired to an isolated SQLite DB and storage paths."""
    db_file = tmp_path / "test_resq.db"
    upload_dir = tmp_path / "uploads"
    output_dir = tmp_path / "outputs"
    upload_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    monkeypatch.setenv("SQLITE_DB_PATH", str(db_file))
    monkeypatch.setenv("YOLO_ALLOW_DOWNLOAD", "false")
    monkeypatch.setenv("POSITIONING_SYSTEM", "NAVIC_ONLY")
    monkeypatch.setenv("GPS_ENABLED", "false")
    monkeypatch.setenv("MULTI_CONSTELLATION_ENABLED", "false")

    from backend.config import get_settings
    from backend.database import init_db
    import backend.models.model_manager as mm

    get_settings.cache_clear()
    settings = get_settings()
    settings.upload_dir = upload_dir
    settings.output_dir = output_dir
    settings.sqlite_db_path = str(db_file)
    mm._MODEL_MANAGER = None
    init_db(db_file)

    from backend.main import create_app

    app = create_app()
    with TestClient(app) as tc:
        yield tc

    get_settings.cache_clear()
    mm._MODEL_MANAGER = None
