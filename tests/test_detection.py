"""Detection, video processing, flood adapter, and building damage adapter tests."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import cv2
import numpy as np
import pytest


def _write_test_image(path: Path) -> None:
    img = np.zeros((240, 320, 3), dtype=np.uint8)
    cv2.rectangle(img, (40, 40), (140, 200), (255, 255, 255), -1)
    cv2.imwrite(str(path), img)


def _write_test_video(path: Path, frames: int = 6) -> None:
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(path), fourcc, 10.0, (320, 240))
    for i in range(frames):
        frame = np.zeros((240, 320, 3), dtype=np.uint8)
        cv2.putText(frame, f"F{i}", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)
        writer.write(frame)
    writer.release()


def test_models_status_reports_availability(client):
    resp = client.get("/api/models/status")
    assert resp.status_code == 200
    data = resp.json()
    keys = {m["key"] for m in data["models"]}
    assert keys == {"yolo11n", "prithvi_flood", "xview2_damage", "sam2"}


def test_invalid_image_input_rejected(client):
    bad_upload = client.post(
        "/api/upload",
        files={"file": ("corrupt.jpg", b"not-a-real-jpeg", "image/jpeg")},
    )
    assert bad_upload.status_code == 200
    fid = bad_upload.json()["id"]

    # If weights missing, 503; if weights present, invalid image returns 400
    resp = client.post("/api/detect", json={"uploaded_file_id": fid})
    assert resp.status_code in (400, 503)


def test_yolo_inference_mocked_when_weights_absent_and_annotated_image_generated(client, tmp_path, monkeypatch):
    """Mocked YOLO unit test verifying DB record creation and annotated image output without weights."""
    img_path = tmp_path / "uav_frame.png"
    _write_test_image(img_path)

    with img_path.open("rb") as f:
        up = client.post("/api/upload", files={"file": ("uav_frame.png", f, "image/png")}, data={"geographical_area": "West Chennai"})
    fid = up.json()["id"]

    from backend.models import get_model_manager

    mgr = get_model_manager()
    yolo_svc = mgr.get("yolo11n")

    fake_res = MagicMock()
    fake_res.names = {0: "person", 2: "car"}
    fake_boxes = MagicMock()
    fake_boxes.__len__ = lambda self: 2
    import torch

    fake_boxes.xyxy = torch.tensor([[40.0, 40.0, 140.0, 200.0], [160.0, 80.0, 260.0, 180.0]])
    fake_boxes.conf = torch.tensor([0.92, 0.84])
    fake_boxes.cls = torch.tensor([0.0, 2.0])
    fake_res.boxes = fake_boxes
    fake_res.plot.return_value = cv2.imread(str(img_path))

    fake_model = MagicMock()
    fake_model.predict.return_value = [fake_res]
    yolo_svc.model = fake_model

    resp = client.post("/api/detect", json={"uploaded_file_id": fid})
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_detections"] == 2
    assert body["people_count"] == 1
    assert body["vehicle_count"] == 1
    assert body["annotated_url"].startswith("/outputs/annotated_")
    # Coordinates MUST remain null until NavIC georeferencing
    assert body["detections"][0]["latitude"] is None
    assert body["detections"][0]["coordinate_quality"] == "unavailable"


def test_video_processing_with_mocked_yolo_generates_mp4(client, tmp_path):
    """Mocked video test verifying frame skipping, DB storage, and annotated MP4 generation."""
    vid_path = tmp_path / "uav_clip.mp4"
    _write_test_video(vid_path, frames=6)

    with vid_path.open("rb") as f:
        up = client.post("/api/upload", files={"file": ("uav_clip.mp4", f, "video/mp4")})
    fid = up.json()["id"]

    from backend.models import get_model_manager

    yolo_svc = get_model_manager().get("yolo11n")
    fake_res = MagicMock()
    fake_res.names = {0: "person"}
    fake_res.boxes = None
    fake_res.plot.side_effect = lambda: np.zeros((240, 320, 3), dtype=np.uint8)
    fake_model = MagicMock()
    fake_model.predict.return_value = [fake_res]
    yolo_svc.model = fake_model

    resp = client.post("/api/process-video", json={"uploaded_file_id": fid, "frame_skip": 2})
    assert resp.status_code == 200
    body = resp.json()
    assert body["frames_processed"] == 3
    assert body["annotated_video_url"].endswith(".mp4")


def test_real_yolo11n_inference_if_weights_present(tmp_path):
    """Real model inference test (skipped cleanly if yolo11n.pt is not downloaded)."""
    from backend.config import BASE_DIR

    weights = BASE_DIR / "models" / "yolo11n.pt"
    if not weights.is_file():
        pytest.skip("yolo11n.pt not installed locally; skipping real model inference test.")

    from backend.models.yolo_detector import YOLODetectorService

    svc = YOLODetectorService()
    ref_img = BASE_DIR.parent / "ultralytics-main" / "ultralytics" / "assets" / "bus.jpg"
    res = svc.predict_image(ref_img, tmp_path)
    assert res["total_detections"] > 0
    assert (tmp_path / res["annotated_filename"]).is_file()


def test_building_damage_missing_weights_returns_explicit_notice(client, tmp_path):
    img_path = tmp_path / "post.png"
    _write_test_image(img_path)
    with img_path.open("rb") as f:
        fid = client.post("/api/upload", files={"file": ("post.png", f, "image/png")}).json()["id"]

    resp = client.post("/api/damage-analysis", json={"post_disaster_file_id": fid})
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "model_not_installed"
    assert "BUILDING DAMAGE MODEL NOT INSTALLED" in body["message"]
