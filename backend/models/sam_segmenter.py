"""Model 4: Optional SAM 2 boundary refinement adapter (not a flood or damage classifier)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.config import get_settings
from backend.models.model_manager import BaseModelService


class SAM2SegmenterService(BaseModelService):
    """Optional SAM 2 prompt-based mask refinement service."""

    model_key = "sam2"
    display_name = "SAM 2 Optional Boundary Refiner"
    default_checkpoint_name = "sam2_hiera_tiny.pt"

    def __init__(self) -> None:
        super().__init__()
        settings = get_settings()
        self.checkpoint_path = settings.resolve_path(settings.sam2_checkpoint_path)
        self.device = settings.sam2_device

    def check_availability(self) -> bool:
        settings = get_settings()
        self.checkpoint_path = settings.resolve_path(settings.sam2_checkpoint_path)
        exists = self.checkpoint_path.is_file()
        if self.model is None and self.status not in {"loading", "processing", "error"}:
            self.status = "installed" if exists else "not_installed"
        return exists

    def load(self) -> None:
        if not self.check_availability():
            self.status = "not_installed"
            self.last_error = (
                f"Optional SAM 2 checkpoint not found at '{self.checkpoint_path}'. "
                "See docs/MODEL_SETUP.md."
            )
            raise FileNotFoundError(self.last_error)

        self.status = "loading"
        try:
            from ultralytics import SAM

            self.model = SAM(str(self.checkpoint_path))
            self.status = "ready"
        except Exception as exc:
            self.model = None
            self.status = "error"
            self.last_error = str(exc)
            raise

    def refine_boxes(self, image_path: Path, bboxes: list[list[float]]) -> dict[str, Any]:
        """Refine segmentation masks for user-selected bounding boxes when SAM 2 is installed."""
        if not self.check_availability():
            return {
                "status": "model_not_installed",
                "masks_count": 0,
                "message": "Optional SAM 2 weights are not installed.",
            }
        if self.model is None:
            self.load()
        self.status = "processing"
        try:
            results = self.model.predict(source=str(image_path), bboxes=bboxes, device=self.device, verbose=False)
            masks = results[0].masks
            count = len(masks.data) if masks is not None else 0
            self.status = "ready"
            return {"status": "completed", "masks_count": count}
        except Exception as exc:
            self.status = "error"
            self.last_error = str(exc)
            raise
