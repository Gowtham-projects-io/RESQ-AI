"""Model 3: xView2-compatible Building Damage Assessment pipeline."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from backend.config import get_settings
from backend.models.model_manager import BaseModelService


DAMAGE_CATEGORIES = ["no-damage", "minor-damage", "major-damage", "destroyed"]


class BuildingDamageService(BaseModelService):
    """xView2-compatible pre/post-disaster building damage assessment service."""

    model_key = "xview2_damage"
    display_name = "xView2 Building Damage Classifier"
    default_checkpoint_name = "xview2_damage.pt"

    def __init__(self) -> None:
        super().__init__()
        settings = get_settings()
        self.checkpoint_path = settings.resolve_path(settings.xview2_checkpoint_path)
        self.device = settings.xview2_device

    def check_availability(self) -> bool:
        settings = get_settings()
        self.checkpoint_path = settings.resolve_path(settings.xview2_checkpoint_path)
        exists = self.checkpoint_path.is_file()
        if self.model is None and self.status not in {"loading", "processing", "error"}:
            self.status = "installed" if exists else "not_installed"
        return exists

    def load(self) -> None:
        if not self.check_availability():
            self.status = "not_installed"
            self.last_error = (
                "BUILDING DAMAGE MODEL NOT INSTALLED — "
                "Compatible pretrained weights or fine-tuning are required."
            )
            raise FileNotFoundError(self.last_error)

        self.status = "loading"
        self.last_error = None
        try:
            import torch

            try:
                self.model = torch.jit.load(str(self.checkpoint_path), map_location=self.device)
            except Exception:
                ckpt = torch.load(str(self.checkpoint_path), map_location=self.device, weights_only=False)
                if not hasattr(ckpt, "eval"):
                    raise RuntimeError(
                        "xView2 checkpoint is a raw state_dict without a forward wrapper. "
                        "Provide a TorchScript or callable PyTorch module (see docs/MODEL_SETUP.md)."
                    )
                self.model = ckpt
            self.model.eval()
            self.status = "ready"
        except Exception as exc:
            self.model = None
            self.status = "error"
            self.last_error = str(exc)
            raise

    def assess_damage(
        self,
        post_image_path: Path,
        output_dir: Path,
        pre_image_path: Path | None = None,
    ) -> dict[str, Any]:
        """Validate pre/post-disaster pair and run damage assessment when weights exist."""
        now_iso = datetime.now(timezone.utc).isoformat()
        if not post_image_path.is_file():
            raise FileNotFoundError(f"Post-disaster image not found: {post_image_path}")
        post_img = cv2.imread(str(post_image_path))
        if post_img is None:
            raise ValueError(f"Invalid post-disaster image: {post_image_path.name}")

        pre_img = None
        if pre_image_path is not None:
            if not pre_image_path.is_file():
                raise FileNotFoundError(f"Pre-disaster image not found: {pre_image_path}")
            pre_img = cv2.imread(str(pre_image_path))
            if pre_img is None:
                raise ValueError(f"Invalid pre-disaster image: {pre_image_path.name}")
            if pre_img.shape[:2] != post_img.shape[:2]:
                pre_img = cv2.resize(pre_img, (post_img.shape[1], post_img.shape[0]))

        if not self.check_availability():
            return {
                "status": "model_not_installed",
                "model_name": self.default_checkpoint_name,
                "records": [],
                "summary": {cat: 0 for cat in DAMAGE_CATEGORIES},
                "annotated_path": None,
                "message": (
                    "BUILDING DAMAGE MODEL NOT INSTALLED\n"
                    "Compatible pretrained weights or fine-tuning are required."
                ),
                "processing_timestamp": now_iso,
            }

        if self.model is None:
            self.load()

        import torch

        self.status = "processing"
        t0 = time.perf_counter()
        try:
            # Prepare 6-channel bitemporal tensor (pre RGB + post RGB) resized to 512x512
            post_rgb = cv2.cvtColor(cv2.resize(post_img, (512, 512)), cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
            if pre_img is not None:
                pre_rgb = cv2.cvtColor(cv2.resize(pre_img, (512, 512)), cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
            else:
                pre_rgb = np.zeros_like(post_rgb)

            stacked = np.concatenate([pre_rgb, post_rgb], axis=-1).transpose(2, 0, 1)
            tensor = torch.from_numpy(stacked).unsqueeze(0).to(self.device)

            with torch.no_grad():
                out = self.model(tensor)
                if isinstance(out, (tuple, list)):
                    out = out[0]
                probs = torch.softmax(out, dim=1)[0].cpu().numpy()

            # Class 0: background, 1..4: no-damage, minor-damage, major-damage, destroyed
            cls_map = probs.argmax(axis=0)
            summary = {cat: 0 for cat in DAMAGE_CATEGORIES}
            records: list[dict[str, Any]] = []
            colors = {
                1: (0, 200, 80),    # no-damage (green)
                2: (0, 190, 255),   # minor-damage (amber)
                3: (0, 100, 255),   # major-damage (orange)
                4: (0, 0, 255),     # destroyed (red)
            }

            overlay = cv2.resize(post_img, (512, 512)).copy()
            for idx, category in enumerate(DAMAGE_CATEGORIES, start=1):
                mask = (cls_map == idx).astype(np.uint8)
                num_labels, _, stats, _ = cv2.connectedComponentsWithStats(mask)
                for lbl in range(1, num_labels):
                    area = int(stats[lbl, cv2.CC_STAT_AREA])
                    if area < 40:
                        continue
                    x = int(stats[lbl, cv2.CC_STAT_LEFT])
                    y = int(stats[lbl, cv2.CC_STAT_TOP])
                    w = int(stats[lbl, cv2.CC_STAT_WIDTH])
                    h = int(stats[lbl, cv2.CC_STAT_HEIGHT])
                    conf = float(probs[idx, y : y + h, x : x + w].mean())
                    summary[category] += 1
                    records.append({
                        "building_class": "building",
                        "damage_category": category,
                        "confidence": round(conf, 4),
                        "bbox": [x, y, x + w, y + h],
                        "latitude": None,
                        "longitude": None,
                        "coordinate_quality": "unavailable",
                    })
                    cv2.rectangle(overlay, (x, y), (x + w, y + h), colors[idx], 2)
                    cv2.putText(overlay, category, (x, max(14, y - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, colors[idx], 1)

            output_dir.mkdir(parents=True, exist_ok=True)
            ann_name = f"damage_{post_image_path.stem}.jpg"
            ann_path = output_dir / ann_name
            cv2.imwrite(str(ann_path), overlay)

            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            self.status = "ready"
            return {
                "status": "completed",
                "model_name": self.checkpoint_path.name,
                "records": records,
                "summary": summary,
                "annotated_path": ann_path,
                "annotated_filename": ann_name,
                "message": f"Assessed {len(records)} building regions in {elapsed_ms} ms.",
                "processing_timestamp": now_iso,
            }
        except Exception as exc:
            self.status = "error"
            self.last_error = str(exc)
            raise
