"""Model 1: Ultralytics YOLO11n object detection & OpenCV video inference service."""

from __future__ import annotations

import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import cv2

from backend.config import BASE_DIR, get_settings
from backend.models.model_manager import BaseModelService


VEHICLE_CLASSES = {"car", "bus", "truck", "motorcycle", "bicycle", "boat", "train", "airplane"}


def _import_yolo():
    """Import ultralytics.YOLO, falling back to sibling reference repo if not pip-installed."""
    try:
        from ultralytics import YOLO

        return YOLO
    except ImportError:
        ref_repo = BASE_DIR.parent / "ultralytics-main"
        if (ref_repo / "ultralytics").exists() and str(ref_repo) not in sys.path:
            sys.path.insert(0, str(ref_repo))
            from ultralytics import YOLO

            return YOLO
        raise


class YOLODetectorService(BaseModelService):
    """Ultralytics YOLO11n detector (no silent substitution with other YOLO versions)."""

    model_key = "yolo11n"
    display_name = "Ultralytics YOLO11n Object Detector"
    default_checkpoint_name = "yolo11n.pt"

    def __init__(self) -> None:
        super().__init__()
        settings = get_settings()
        self.checkpoint_path = settings.resolve_path(settings.yolo_model_path)
        self.onnx_path = self.checkpoint_path.with_suffix(".onnx")
        self.default_conf = settings.yolo_confidence
        self.default_imgsz = settings.yolo_image_size
        self.device = settings.yolo_device
        self.allow_download = settings.yolo_allow_download
        self._loaded_onnx = False

    def check_availability(self) -> bool:
        settings = get_settings()
        self.checkpoint_path = settings.resolve_path(settings.yolo_model_path)
        self.onnx_path = self.checkpoint_path.with_suffix(".onnx")
        exists = self.checkpoint_path.is_file() or (settings.yolo_use_onnx and self.onnx_path.is_file())
        if self.model is None and self.status not in {"loading", "processing", "error"}:
            self.status = "installed" if exists else "not_installed"
        return exists

    def load(self, use_onnx: bool | None = None) -> None:
        settings = get_settings()
        want_onnx = settings.yolo_use_onnx if use_onnx is None else use_onnx
        target = self.onnx_path if (want_onnx and self.onnx_path.is_file()) else self.checkpoint_path

        if not target.is_file() and not settings.yolo_allow_download:
            self.status = "not_installed"
            self.last_error = (
                f"YOLO11n weights not found at '{target}'. "
                "Place yolo11n.pt in models/ or set YOLO_ALLOW_DOWNLOAD=true (see docs/MODEL_SETUP.md)."
            )
            raise FileNotFoundError(self.last_error)

        self.status = "loading"
        self.last_error = None
        try:
            YOLO = _import_yolo()
            # Ensure we only load yolo11n explicitly
            load_target = str(target) if target.is_file() else "yolo11n.pt"
            self.model = YOLO(load_target, task="detect")
            self._loaded_onnx = str(load_target).endswith(".onnx")
            self.status = "ready"
        except Exception as exc:
            self.model = None
            self.status = "error"
            self.last_error = str(exc)
            raise

    def export_onnx(self) -> Path:
        """Optionally export yolo11n.pt to ONNX for CPU optimization."""
        if self.model is None or self._loaded_onnx:
            self.load(use_onnx=False)
        exported = self.model.export(format="onnx", imgsz=self.default_imgsz)
        return Path(exported)

    def predict_image(
        self,
        image_path: Path,
        output_dir: Path,
        conf: float | None = None,
        imgsz: int | None = None,
        use_onnx: bool = False,
    ) -> dict[str, Any]:
        """Run YOLO11n inference on a single image and save annotated output."""
        if not image_path.is_file():
            raise FileNotFoundError(f"Image file not found: {image_path}")

        img = cv2.imread(str(image_path))
        if img is None:
            raise ValueError(f"Invalid or unreadable image file: {image_path.name}")

        if use_onnx and self.onnx_path.is_file() and not self._loaded_onnx:
            self.load(use_onnx=True)
        elif self.model is None:
            self.load(use_onnx=use_onnx)

        self.status = "processing"
        t0 = time.perf_counter()
        try:
            confidence = conf if conf is not None else self.default_conf
            size = imgsz if imgsz is not None else self.default_imgsz
            results = self.model.predict(
                source=str(image_path),
                conf=confidence,
                imgsz=size,
                device=self.device,
                save=False,
                verbose=False,
            )
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            res = results[0]
            now_iso = datetime.now(timezone.utc).isoformat()

            detections: list[dict[str, Any]] = []
            people_count = 0
            vehicle_count = 0
            names = res.names or {}

            if res.boxes is not None and len(res.boxes) > 0:
                xyxy_list = res.boxes.xyxy.cpu().tolist()
                conf_list = res.boxes.conf.cpu().tolist()
                cls_list = res.boxes.cls.cpu().tolist()
                for box, score, cls_id in zip(xyxy_list, conf_list, cls_list):
                    label = str(names.get(int(cls_id), f"class_{int(cls_id)}"))
                    if label == "person":
                        people_count += 1
                    elif label in VEHICLE_CLASSES:
                        vehicle_count += 1
                    detections.append({
                        "frame_index": 0,
                        "track_id": None,
                        "class_name": label,
                        "confidence": round(float(score), 4),
                        "bbox": [round(float(v), 2) for v in box],
                        "timestamp": now_iso,
                        "latitude": None,
                        "longitude": None,
                        "positioning_source": None,
                        "coordinate_quality": "unavailable",
                    })

            output_dir.mkdir(parents=True, exist_ok=True)
            annotated_filename = f"annotated_{image_path.stem}.jpg"
            annotated_path = output_dir / annotated_filename
            plotted = res.plot()
            cv2.imwrite(str(annotated_path), plotted)

            self.status = "ready"
            return {
                "model_name": os.path.basename(str(self.onnx_path if self._loaded_onnx else self.checkpoint_path)),
                "status": "completed",
                "processing_time_ms": elapsed_ms,
                "total_detections": len(detections),
                "people_count": people_count,
                "vehicle_count": vehicle_count,
                "annotated_path": annotated_path,
                "annotated_filename": annotated_filename,
                "detections": detections,
                "notice": (
                    "Note: Detected people are visual detections only — not confirmed victims. "
                    "Coordinates remain null until NavIC + camera georeferencing completes."
                ),
            }
        except Exception as exc:
            self.status = "error"
            self.last_error = str(exc)
            raise

    def process_video(
        self,
        video_path: Path,
        output_dir: Path,
        frame_skip: int = 5,
        conf: float | None = None,
        enable_tracking: bool = False,
        max_frames: int | None = None,
        progress_cb: Any = None,
    ) -> dict[str, Any]:
        """Process UAV MP4 video frame-by-frame to conserve RAM and generate annotated MP4."""
        if not video_path.is_file():
            raise FileNotFoundError(f"Video file not found: {video_path}")

        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise ValueError(f"Invalid or unreadable video file: {video_path.name}")

        if self.model is None:
            self.load()

        self.status = "processing"
        t0 = time.perf_counter()
        writer = None
        try:
            fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 640)
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 480)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

            output_dir.mkdir(parents=True, exist_ok=True)
            out_name = f"annotated_{video_path.stem}.mp4"
            out_path = output_dir / out_name
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            out_fps = max(1.0, fps / max(1, frame_skip))
            writer = cv2.VideoWriter(str(out_path), fourcc, out_fps, (width, height))

            confidence = conf if conf is not None else self.default_conf
            detections: list[dict[str, Any]] = []
            people_count = 0
            vehicle_count = 0
            frame_idx = 0
            processed = 0

            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                if max_frames is not None and processed >= max_frames:
                    break

                if frame_idx % frame_skip == 0:
                    if enable_tracking:
                        results = self.model.track(
                            source=frame,
                            conf=confidence,
                            imgsz=self.default_imgsz,
                            device=self.device,
                            persist=True,
                            verbose=False,
                        )
                    else:
                        results = self.model.predict(
                            source=frame,
                            conf=confidence,
                            imgsz=self.default_imgsz,
                            device=self.device,
                            save=False,
                            verbose=False,
                        )

                    res = results[0]
                    names = res.names or {}
                    frame_ts = datetime.now(timezone.utc).isoformat()
                    if res.boxes is not None and len(res.boxes) > 0:
                        xyxy_list = res.boxes.xyxy.cpu().tolist()
                        conf_list = res.boxes.conf.cpu().tolist()
                        cls_list = res.boxes.cls.cpu().tolist()
                        id_list = (
                            res.boxes.id.int().cpu().tolist()
                            if (enable_tracking and res.boxes.id is not None)
                            else [None] * len(xyxy_list)
                        )
                        for box, score, cls_id, tid in zip(xyxy_list, conf_list, cls_list, id_list):
                            label = str(names.get(int(cls_id), f"class_{int(cls_id)}"))
                            if label == "person":
                                people_count += 1
                            elif label in VEHICLE_CLASSES:
                                vehicle_count += 1
                            detections.append({
                                "frame_index": frame_idx,
                                "track_id": tid,
                                "class_name": label,
                                "confidence": round(float(score), 4),
                                "bbox": [round(float(v), 2) for v in box],
                                "timestamp": frame_ts,
                                "latitude": None,
                                "longitude": None,
                                "positioning_source": None,
                                "coordinate_quality": "unavailable",
                            })

                    annotated_frame = res.plot()
                    cv2.putText(
                        annotated_frame,
                        f"Frame {frame_idx} | t={frame_idx / fps:.2f}s",
                        (12, 28),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.65,
                        (255, 255, 255),
                        2,
                    )
                    writer.write(annotated_frame)
                    processed += 1
                    if progress_cb and total_frames > 0:
                        progress_cb(min(100, int((frame_idx / total_frames) * 100)))

                frame_idx += 1

            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            self.status = "ready"
            return {
                "model_name": self.checkpoint_path.name,
                "status": "completed",
                "frames_total": total_frames or frame_idx,
                "frames_processed": processed,
                "frame_skip": frame_skip,
                "processing_time_ms": elapsed_ms,
                "total_detections": len(detections),
                "people_detections": people_count,
                "vehicle_detections": vehicle_count,
                "annotated_path": out_path,
                "annotated_filename": out_name,
                "detections": detections,
                "notice": (
                    "Tracking IDs (if enabled) are frame-to-frame visual associations only, not real-world identities."
                ),
            }
        except Exception as exc:
            self.status = "error"
            self.last_error = str(exc)
            raise
        finally:
            cap.release()
            if writer is not None:
                writer.release()
