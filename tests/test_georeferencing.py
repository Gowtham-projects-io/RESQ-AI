"""Georeferencing camera ray-ground intersection, missing metadata, and GCP validation tests."""

from __future__ import annotations

from datetime import datetime, timezone

from backend.geospatial import georeference_detection, validate_against_gcps


def test_nadir_georeference_coordinate_transformation():
    navic_obs = {
        "latitude": 13.0827,
        "longitude": 80.2707,
        "altitude": 100.0,
        "receiver_accuracy": 3.0,
        "validation_status": "valid_navic",
    }
    camera_meta = {
        "focal_length_px": 1000.0,
        "image_width": 1920,
        "image_height": 1080,
        "roll_deg": 0.0,
        "pitch_deg": -90.0,
        "yaw_deg": 0.0,
    }
    # Center pixel bottom -> directly below UAV
    geo = georeference_detection([910, 440, 1010, 540], navic_obs, camera_meta, terrain_elevation_m=0.0)
    assert abs(geo["latitude"] - 13.0827) < 1e-4
    assert abs(geo["longitude"] - 80.2707) < 1e-4
    assert geo["positioning_source"] == "NAVIC_ONLY"

    gcp_res = validate_against_gcps([geo], [{"latitude": 13.0827, "longitude": 80.2707}])
    assert gcp_res["validated"] is True
    assert gcp_res["meets_10m_target"] is True


def test_missing_navic_or_camera_orientation_fails_cleanly(client):
    from backend.database import get_connection

    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO UploadedFiles (filename, safe_filename, file_type, file_path, size_bytes, upload_timestamp) "
            "VALUES ('a.jpg','a.jpg','image','a.jpg',100,'2026-12-01T10:00:00Z')"
        )
        fid = cur.lastrowid
        conn.execute(
            "INSERT INTO DetectionRecords (uploaded_file_id, class_name, confidence, bbox, timestamp) "
            "VALUES (?, 'person', 0.9, '[100,100,200,200]', '2026-12-01T10:00:00Z')",
            (fid,),
        )

    # Missing NavIC observation
    r_missing_nav = client.post(
        "/api/georeference",
        json={"uploaded_file_id": fid, "camera_metadata": {"focal_length_px": 1000}},
    )
    assert r_missing_nav.status_code == 200
    assert r_missing_nav.json()["status"] == "unavailable"
    assert "GEOREFERENCING UNAVAILABLE" in r_missing_nav.json()["message"]

    # Add valid NavIC, omit camera orientation -> must fail georeferencing
    now_iso = datetime.now(timezone.utc).isoformat()
    client.post(
        "/api/navic/data",
        json={
            "payload": {
                "constellation_source": "NAVIC",
                "latitude": 13.08,
                "longitude": 80.27,
                "altitude": 80.0,
                "timestamp": now_iso,
                "positioning_status": "valid",
            },
            "format": "json",
        },
    )
    r_missing_cam = client.post(
        "/api/georeference",
        json={"uploaded_file_id": fid, "camera_metadata": {"focal_length_px": 1000}},
    )
    assert r_missing_cam.status_code == 200
    assert r_missing_cam.json()["status"] == "unavailable"
    assert "GEOREFERENCING UNAVAILABLE" in r_missing_cam.json()["message"]
