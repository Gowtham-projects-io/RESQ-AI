"""SQLite database initialization and connection helpers for RESQ-AI."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from backend.config import get_settings


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS UploadedFiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    safe_filename TEXT NOT NULL,
    file_type TEXT NOT NULL,
    file_path TEXT NOT NULL,
    size_bytes INTEGER NOT NULL DEFAULT 0,
    upload_timestamp TEXT NOT NULL,
    processing_status TEXT NOT NULL DEFAULT 'uploaded',
    geographical_area TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS DetectionRecords (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uploaded_file_id INTEGER NOT NULL,
    frame_index INTEGER DEFAULT 0,
    track_id INTEGER,
    class_name TEXT NOT NULL,
    confidence REAL NOT NULL,
    bbox TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    latitude REAL,
    longitude REAL,
    positioning_source TEXT,
    coordinate_quality TEXT NOT NULL DEFAULT 'unavailable',
    uncertainty_m REAL,
    model_name TEXT NOT NULL DEFAULT 'yolo11n.pt',
    annotated_path TEXT,
    geographical_area TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (uploaded_file_id) REFERENCES UploadedFiles(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS NavICObservations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    receiver_id TEXT NOT NULL,
    latitude REAL,
    longitude REAL,
    altitude REAL,
    timestamp TEXT NOT NULL,
    positioning_status TEXT NOT NULL,
    satellites_used INTEGER DEFAULT 0,
    constellation_source TEXT NOT NULL,
    signal_info TEXT,
    receiver_accuracy REAL,
    position_age_s REAL,
    validation_status TEXT NOT NULL,
    rejection_reason TEXT,
    raw_payload TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS FloodAnalysis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uploaded_file_id INTEGER NOT NULL,
    flooded_pixel_count INTEGER NOT NULL DEFAULT 0,
    total_pixel_count INTEGER NOT NULL DEFAULT 0,
    estimated_area REAL,
    crs TEXT,
    spatial_resolution_m REAL,
    mask_path TEXT,
    model_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'completed',
    uncertainty_info TEXT,
    geographical_area TEXT,
    processing_timestamp TEXT NOT NULL,
    is_demo INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (uploaded_file_id) REFERENCES UploadedFiles(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS DamageRecords (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uploaded_file_id INTEGER NOT NULL,
    building_class TEXT NOT NULL DEFAULT 'building',
    damage_category TEXT NOT NULL,
    confidence REAL,
    bbox TEXT,
    latitude REAL,
    longitude REAL,
    coordinate_quality TEXT NOT NULL DEFAULT 'unavailable',
    model_name TEXT NOT NULL,
    annotated_path TEXT,
    geographical_area TEXT,
    processing_timestamp TEXT NOT NULL,
    is_demo INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (uploaded_file_id) REFERENCES UploadedFiles(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS ResponseRecommendations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    location_id TEXT NOT NULL,
    zone_name TEXT,
    priority_score REAL NOT NULL,
    priority_level TEXT NOT NULL,
    factor_scores TEXT NOT NULL,
    recommendation TEXT NOT NULL,
    supporting_evidence TEXT NOT NULL,
    missing_evidence TEXT NOT NULL,
    agent_trace TEXT,
    mode TEXT NOT NULL DEFAULT 'deterministic',
    timestamp TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS StudyAreas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    area_name TEXT NOT NULL UNIQUE,
    zone_name TEXT NOT NULL,
    districts TEXT NOT NULL,
    boundary_reference TEXT NOT NULL,
    crs TEXT NOT NULL DEFAULT 'EPSG:4326'
);

CREATE INDEX IF NOT EXISTS idx_detections_file ON DetectionRecords(uploaded_file_id);
CREATE INDEX IF NOT EXISTS idx_detections_area ON DetectionRecords(geographical_area);
CREATE INDEX IF NOT EXISTS idx_navic_status ON NavICObservations(validation_status, timestamp);
CREATE INDEX IF NOT EXISTS idx_flood_file ON FloodAnalysis(uploaded_file_id);
CREATE INDEX IF NOT EXISTS idx_damage_file ON DamageRecords(uploaded_file_id);
"""


def get_db_path(db_path: str | Path | None = None) -> Path:
    """Resolve the active SQLite database path."""
    if db_path is not None:
        return Path(db_path)
    return get_settings().resolve_path(get_settings().sqlite_db_path)


def init_db(db_path: str | Path | None = None) -> Path:
    """Initialize SQLite schema and return the database path."""
    path = get_db_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(path)) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    return path


@contextmanager
def get_connection(db_path: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection configured with Row factory and FK enforcement."""
    path = get_db_path(db_path)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
