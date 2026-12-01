"""API, upload validation, CMA boundary, GeoJSON, and CSV report tests."""

from __future__ import annotations

import io
import json

import cv2
import numpy as np


def _dummy_png_bytes() -> bytes:
    img = np.zeros((120, 160, 3), dtype=np.uint8)
    cv2.rectangle(img, (20, 20), (80, 100), (0, 200, 255), -1)
    ok, buf = cv2.imencode(".png", img)
    assert ok
    return buf.tobytes()


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["positioning_system"] == "NAVIC_ONLY"
    assert data["gps_enabled"] is False
    assert data["multi_constellation_enabled"] is False
    assert data["cma_boundary_loaded"] is True


def test_file_upload_validation_and_traversal_protection(client):
    # Valid PNG upload with path traversal characters in filename
    files = {"file": ("../../etc/passwd_uav.png", _dummy_png_bytes(), "image/png")}
    resp = client.post("/api/upload", files=files, data={"geographical_area": "South Chennai"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["file_type"] == "image"
    assert "/" not in data["safe_filename"]
    assert "\\" not in data["safe_filename"]
    assert data["geographical_area"] == "South Chennai"

    # Unsupported extension rejected
    bad = client.post(
        "/api/upload",
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad.status_code == 400

    # Empty file rejected
    empty = client.post(
        "/api/upload",
        files={"file": ("empty.jpg", b"", "image/jpeg")},
    )
    assert empty.status_code == 400


def test_cma_boundary_and_zones(client):
    b_resp = client.get("/api/cma/boundary")
    assert b_resp.status_code == 200
    gj = b_resp.json()
    assert gj["type"] == "FeatureCollection"
    assert len(gj["features"]) >= 4
    assert gj["metadata"]["target_cma_area_km2"] == 5904

    z_resp = client.get("/api/cma/zones")
    assert z_resp.status_code == 200
    zones = z_resp.json()["zones"]
    zone_names = {z["zone_name"] for z in zones}
    assert "North Chennai" in zone_names
    assert "Central Chennai" in zone_names
    assert "South Chennai" in zone_names
    assert "Outer South" in zone_names


def test_geojson_and_csv_exports_exclude_ungeoreferenced_points_from_geojson(client):
    from backend.database import get_connection

    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO UploadedFiles (filename, safe_filename, file_type, file_path, size_bytes, upload_timestamp, geographical_area) "
            "VALUES ('a.jpg','a.jpg','image','a.jpg',100,'2026-12-01T10:00:00Z','Central Chennai')"
        )
        fid = cur.lastrowid
        # One ungeoreferenced, one valid NavIC georeferenced
        conn.execute(
            "INSERT INTO DetectionRecords (uploaded_file_id, class_name, confidence, bbox, timestamp, coordinate_quality, geographical_area) "
            "VALUES (?, 'person', 0.9, '[1,2,3,4]', '2026-12-01T10:00:00Z', 'unavailable', 'Central Chennai')",
            (fid,),
        )
        conn.execute(
            "INSERT INTO DetectionRecords (uploaded_file_id, class_name, confidence, bbox, timestamp, latitude, longitude, positioning_source, coordinate_quality, geographical_area) "
            "VALUES (?, 'car', 0.88, '[10,20,30,40]', '2026-12-01T10:00:00Z', 13.06, 80.25, 'NAVIC_ONLY', 'navic_georeferenced (live)', 'Central Chennai')",
            (fid,),
        )

    gj_resp = client.get("/api/reports/geojson")
    assert gj_resp.status_code == 200
    gj = gj_resp.json()
    assert gj["metadata"]["exported_features"] == 1
    assert gj["metadata"]["ungeoreferenced_detections_excluded"] == 1
    assert gj["features"][0]["geometry"]["coordinates"] == [80.25, 13.06]

    csv_resp = client.get("/api/reports/csv")
    assert csv_resp.status_code == 200
    assert "person" in csv_resp.text
    assert "car" in csv_resp.text


def test_invalid_api_requests_return_clean_errors(client):
    r1 = client.post("/api/detect", json={"uploaded_file_id": 99999})
    assert r1.status_code == 404
    r2 = client.post("/api/georeference", json={"uploaded_file_id": 99999})
    assert r2.status_code == 404
    r3 = client.post("/api/evaluate", json={"task": "unknown"})
    assert r3.status_code == 400
