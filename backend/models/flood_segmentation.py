"""Model 2: Prithvi-EO 2.0 Satellite Flood Segmentation adapter & tiled GeoTIFF processor."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from pyproj import CRS
from rasterio.windows import Window

from backend.config import get_settings
from backend.models.model_manager import BaseModelService


# Prithvi-EO 2.0 (Sen1Floods11 / HLS 6-band or Sentinel-2) band expectations
SUPPORTED_BAND_COUNTS = {2, 3, 4, 6, 12, 13}


class FloodSegmentationService(BaseModelService):
    """IBM/NASA Prithvi-EO 2.0 flood segmentation service with honest missing-checkpoint handling."""

    model_key = "prithvi_flood"
    display_name = "Prithvi-EO 2.0 Flood Segmentation"
    default_checkpoint_name = "prithvi_eo_v2_flood.pt"

    def __init__(self) -> None:
        super().__init__()
        settings = get_settings()
        self.checkpoint_path = settings.resolve_path(settings.prithvi_checkpoint_path)
        self.device = settings.prithvi_device

    def check_availability(self) -> bool:
        settings = get_settings()
        self.checkpoint_path = settings.resolve_path(settings.prithvi_checkpoint_path)
        exists = self.checkpoint_path.is_file()
        if self.model is None and self.status not in {"loading", "processing", "error"}:
            self.status = "installed" if exists else "not_installed"
        return exists

    def load(self) -> None:
        if not self.check_availability():
            self.status = "not_installed"
            self.last_error = (
                f"Prithvi-EO 2.0 flood checkpoint not found at '{self.checkpoint_path}'. "
                "See docs/MODEL_SETUP.md for compatible Prithvi-EO-2.0-300M / Sen1Floods11 weights."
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
                        "Checkpoint is a raw state_dict without Prithvi model wrapper. "
                        "Export a TorchScript or TerraTorch Prithvi-EO 2.0 module (see docs/MODEL_SETUP.md)."
                    )
                self.model = ckpt
            self.model.eval()
            self.status = "ready"
        except Exception as exc:
            self.model = None
            self.status = "error"
            self.last_error = str(exc)
            raise

    @staticmethod
    def inspect_raster(raster_path: Path) -> dict[str, Any]:
        """Validate satellite GeoTIFF bands, CRS, and spatial resolution."""
        if not raster_path.is_file():
            raise FileNotFoundError(f"Satellite raster not found: {raster_path}")
        with rasterio.open(str(raster_path)) as src:
            crs_str = src.crs.to_string() if src.crs else None
            res_x, res_y = src.res
            pixel_area_m2: float | None = None
            res_m: float | None = None

            if src.crs:
                crs_obj = CRS.from_user_input(src.crs)
                if crs_obj.is_projected:
                    res_m = float((abs(res_x) + abs(res_y)) / 2.0)
                    pixel_area_m2 = float(abs(res_x * res_y))
                elif crs_obj.is_geographic:
                    # Approximate ground resolution at Chennai latitude (~13.08 N) only when CRS is WGS84
                    lat_mid = (src.bounds.bottom + src.bounds.top) / 2.0
                    meters_per_deg_lat = 110574.0
                    meters_per_deg_lon = 111320.0 * float(np.cos(np.radians(lat_mid)))
                    dx_m = abs(res_x) * meters_per_deg_lon
                    dy_m = abs(res_y) * meters_per_deg_lat
                    res_m = round((dx_m + dy_m) / 2.0, 3)
                    pixel_area_m2 = dx_m * dy_m

            return {
                "width": src.width,
                "height": src.height,
                "bands": src.count,
                "dtype": str(src.dtypes[0]),
                "crs": crs_str,
                "res_x": float(res_x),
                "res_y": float(res_y),
                "spatial_resolution_m": res_m,
                "pixel_area_m2": pixel_area_m2,
                "bounds": [src.bounds.left, src.bounds.bottom, src.bounds.right, src.bounds.top],
                "band_compatible": src.count in SUPPORTED_BAND_COUNTS,
            }

    def analyze_flood(
        self,
        raster_path: Path,
        output_dir: Path,
        tile_size: int = 512,
        reference_path: Path | None = None,
    ) -> dict[str, Any]:
        """Validate satellite imagery and run tiled flood segmentation when checkpoint is installed."""
        meta = self.inspect_raster(raster_path)
        now_iso = datetime.now(timezone.utc).isoformat()

        if not meta["band_compatible"]:
            return {
                "status": "incompatible_input",
                "model_name": self.default_checkpoint_name,
                "flooded_pixel_count": 0,
                "total_pixel_count": meta["width"] * meta["height"],
                "estimated_area_sqkm": None,
                "crs": meta["crs"],
                "spatial_resolution_m": meta["spatial_resolution_m"],
                "mask_path": None,
                "uncertainty_info": f"Unsupported band count ({meta['bands']}). Expected one of {sorted(SUPPORTED_BAND_COUNTS)}.",
                "message": (
                    "Input raster band layout is incompatible with Prithvi-EO 2.0. "
                    "Do not mix SAR and optical checkpoints without verifying band schema."
                ),
                "processing_timestamp": now_iso,
                "raster_metadata": meta,
            }

        if not self.check_availability():
            return {
                "status": "model_not_installed",
                "model_name": self.default_checkpoint_name,
                "flooded_pixel_count": 0,
                "total_pixel_count": meta["width"] * meta["height"],
                "estimated_area_sqkm": None,
                "crs": meta["crs"],
                "spatial_resolution_m": meta["spatial_resolution_m"],
                "mask_path": None,
                "uncertainty_info": "Prithvi-EO 2.0 checkpoint is not installed; no mask generated.",
                "message": (
                    "FLOOD MODEL NOT INSTALLED — Validated raster metadata successfully, "
                    "but Prithvi-EO 2.0 checkpoint weights are required before generating flood masks."
                ),
                "processing_timestamp": now_iso,
                "raster_metadata": meta,
            }

        if self.model is None:
            self.load()

        import torch

        self.status = "processing"
        t0 = time.perf_counter()
        try:
            flood_mask = np.zeros((meta["height"], meta["width"]), dtype=np.uint8)
            conf_sum = 0.0
            tile_count = 0

            with rasterio.open(str(raster_path)) as src:
                for row_off in range(0, src.height, tile_size):
                    for col_off in range(0, src.width, tile_size):
                        win_w = min(tile_size, src.width - col_off)
                        win_h = min(tile_size, src.height - row_off)
                        window = Window(col_off, row_off, win_w, win_h)
                        arr = src.read(window=window).astype(np.float32)

                        # Standardize per band safely
                        mean = arr.mean(axis=(1, 2), keepdims=True)
                        std = arr.std(axis=(1, 2), keepdims=True) + 1e-6
                        norm = (arr - mean) / std
                        tensor = torch.from_numpy(norm).unsqueeze(0).to(self.device)

                        with torch.no_grad():
                            logits = self.model(tensor)
                            if isinstance(logits, (tuple, list)):
                                logits = logits[0]
                            if logits.ndim == 4 and logits.shape[1] >= 2:
                                probs = torch.softmax(logits, dim=1)[:, 1]
                            else:
                                probs = torch.sigmoid(logits.squeeze(1))
                            tile_mask = (probs[0] > 0.5).cpu().numpy().astype(np.uint8)
                            conf_sum += float(probs.mean().cpu().item())
                            tile_count += 1

                        flood_mask[row_off : row_off + win_h, col_off : col_off + win_w] = tile_mask

            flooded_pixels = int(flood_mask.sum())
            total_pixels = int(flood_mask.size)

            # Area computed ONLY with valid CRS & spatial resolution
            est_area_sqkm: float | None = None
            if meta["crs"] and meta["pixel_area_m2"]:
                est_area_sqkm = round((flooded_pixels * meta["pixel_area_m2"]) / 1e6, 6)

            output_dir.mkdir(parents=True, exist_ok=True)
            mask_name = f"flood_mask_{raster_path.stem}.png"
            mask_path = output_dir / mask_name
            import cv2

            vis = np.zeros((flood_mask.shape[0], flood_mask.shape[1], 3), dtype=np.uint8)
            vis[flood_mask == 1] = [255, 140, 0]  # Cyan/blue-tinted flood overlay in BGR
            cv2.imwrite(str(mask_path), vis)

            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            temporal_note = (
                "Temporal reference provided." if reference_path else "No temporal baseline provided; permanent water not separated."
            )
            self.status = "ready"
            return {
                "status": "completed",
                "model_name": self.checkpoint_path.name,
                "flooded_pixel_count": flooded_pixels,
                "total_pixel_count": total_pixels,
                "estimated_area_sqkm": est_area_sqkm,
                "crs": meta["crs"],
                "spatial_resolution_m": meta["spatial_resolution_m"],
                "mask_path": mask_path,
                "mask_filename": mask_name,
                "uncertainty_info": f"Mean flood probability: {conf_sum / max(1, tile_count):.4f}. {temporal_note}",
                "message": f"Completed tiled flood segmentation in {elapsed_ms} ms.",
                "processing_timestamp": now_iso,
                "raster_metadata": meta,
            }
        except Exception as exc:
            self.status = "error"
            self.last_error = str(exc)
            raise
