"""UAV Camera + NavIC-Only Ray-Ground Intersection Georeferencing Engine."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from pyproj import Transformer


WGS84 = "EPSG:4326"
UTM_CHENNAI = "EPSG:32644"
_TO_UTM = Transformer.from_crs(WGS84, UTM_CHENNAI, always_xy=True)
_TO_WGS = Transformer.from_crs(UTM_CHENNAI, WGS84, always_xy=True)


REQUIRED_CAMERA_KEYS = ("focal_length_px", "image_width", "image_height", "roll_deg", "pitch_deg", "yaw_deg")


def _rotation_matrix_zyx(roll_deg: float, pitch_deg: float, yaw_deg: float) -> np.ndarray:
    """Build 3x3 camera-to-world (ENU) rotation matrix.

    Conventions:
      - pitch_deg = -90 means nadir (straight down toward ground -Z).
      - pitch_deg = 0 means horizon forward (+Y North when yaw=0).
      - yaw_deg = 0 points North (+Y), 90 points East (+X).
    """
    r = math.radians(roll_deg)
    # Offset pitch so -90 deg (nadir) aligns optical +Z_cam with world -Z
    p = math.radians(pitch_deg + 90.0)
    y = math.radians(yaw_deg)

    # Camera frame: x right, y down, z forward (optical axis)
    # At nadir (r=0, p=0, y=0): cam +z -> world -z; cam +x -> world +x (East); cam +y -> world -y (South)
    R_base = np.array([
        [1.0, 0.0, 0.0],
        [0.0, -1.0, 0.0],
        [0.0, 0.0, -1.0],
    ])
    Rx = np.array([[1, 0, 0], [0, math.cos(r), -math.sin(r)], [0, math.sin(r), math.cos(r)]])
    Ry = np.array([[math.cos(p), 0, math.sin(p)], [0, 1, 0], [-math.sin(p), 0, math.cos(p)]])
    # Clockwise azimuth yaw around world Z
    Rz = np.array([[math.cos(-y), -math.sin(-y), 0], [math.sin(-y), math.cos(-y), 0], [0, 0, 1]])
    return Rz @ Ry @ Rx @ R_base


def _undistort_pixel(u: float, v: float, cx: float, cy: float, f: float, k1: float = 0.0, k2: float = 0.0) -> tuple[float, float]:
    """Apply radial lens distortion correction in normalized image coordinates."""
    xn = (u - cx) / f
    yn = (v - cy) / f
    if k1 == 0.0 and k2 == 0.0:
        return xn, yn
    r2 = xn * xn + yn * yn
    factor = 1.0 + k1 * r2 + k2 * r2 * r2
    if factor <= 0.1:
        return xn, yn
    return xn / factor, yn / factor


def georeference_detection(
    bbox: list[float],
    navic_obs: dict[str, Any],
    camera_meta: dict[str, Any],
    terrain_elevation_m: float = 0.0,
) -> dict[str, Any]:
    """Project detection bottom-center pixel onto ground plane using validated NavIC + camera model."""
    val_status = str(navic_obs.get("validation_status") or "")
    if val_status not in {"valid_navic", "historical_demo_navic"}:
        raise ValueError(
            "GEOREFERENCING UNAVAILABLE: Required validated NavIC observation is missing or rejected."
        )

    missing = [k for k in REQUIRED_CAMERA_KEYS if camera_meta.get(k) is None]
    if missing:
        raise ValueError(
            f"GEOREFERENCING UNAVAILABLE: Required camera metadata missing ({', '.join(missing)})."
        )

    uav_lat = float(navic_obs["latitude"])
    uav_lon = float(navic_obs["longitude"])
    uav_alt = navic_obs.get("altitude")
    if uav_alt is None:
        raise ValueError("GEOREFERENCING UNAVAILABLE: NavIC altitude is required for ray-ground intersection.")

    agl = float(uav_alt) - float(terrain_elevation_m)
    if agl <= 0.5:
        raise ValueError(f"GEOREFERENCING UNAVAILABLE: UAV height above ground ({agl:.2f}m) must be > 0.5m.")

    f = float(camera_meta["focal_length_px"])
    if f <= 0:
        raise ValueError("Invalid camera focal_length_px; must be > 0.")

    w = float(camera_meta["image_width"])
    h = float(camera_meta["image_height"])
    cx = float(camera_meta.get("principal_point_x") or (w / 2.0))
    cy = float(camera_meta.get("principal_point_y") or (h / 2.0))
    k1 = float(camera_meta.get("k1") or 0.0)
    k2 = float(camera_meta.get("k2") or 0.0)

    # Bottom-center of bounding box approximates ground contact point
    u = (float(bbox[0]) + float(bbox[2])) / 2.0
    v = float(bbox[3])

    xn, yn = _undistort_pixel(u, v, cx, cy, f, k1=k1, k2=k2)
    ray_cam = np.array([xn, yn, 1.0], dtype=np.float64)
    ray_cam /= np.linalg.norm(ray_cam)

    R = _rotation_matrix_zyx(
        float(camera_meta["roll_deg"]),
        float(camera_meta["pitch_deg"]),
        float(camera_meta["yaw_deg"]),
    )
    ray_world = R @ ray_cam

    # Ray must point downward (world -Z) to intersect ground plane
    if ray_world[2] >= -1e-4:
        raise ValueError("Camera ray does not intersect ground plane (pointing at or above horizon).")

    uav_e, uav_n = _TO_UTM.transform(uav_lon, uav_lat)
    # Apply camera-to-NavIC-antenna lever arm offset in ENU meters if provided
    offset = camera_meta.get("antenna_offset_m") or [0.0, 0.0, 0.0]
    cam_e = uav_e + float(offset[0])
    cam_n = uav_n + float(offset[1])
    cam_agl = agl + float(offset[2])

    t = -cam_agl / ray_world[2]
    ground_e = cam_e + t * ray_world[0]
    ground_n = cam_n + t * ray_world[1]
    ground_lon, ground_lat = _TO_WGS.transform(ground_e, ground_n)

    # Propagate receiver uncertainty + angular projection uncertainty (approx 1.0 deg attitude error)
    rx_acc = float(navic_obs.get("receiver_accuracy") or 5.0)
    att_err_m = t * math.radians(1.0)
    total_uncertainty_m = round(math.hypot(rx_acc, att_err_m), 2)

    is_demo = val_status == "historical_demo_navic"
    return {
        "latitude": round(float(ground_lat), 7),
        "longitude": round(float(ground_lon), 7),
        "positioning_source": "NAVIC_HISTORICAL_DEMO" if is_demo else "NAVIC_ONLY",
        "coordinate_quality": f"navic_georeferenced ({'historical_demo' if is_demo else 'live'})",
        "uncertainty_m": total_uncertainty_m,
        "crs": WGS84,
        "slant_range_m": round(float(t), 2),
    }


def validate_against_gcps(
    predictions: list[dict[str, Any]],
    gcps: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compute positional error metrics against independent Ground Control Points (target < 10m)."""
    if not predictions or not gcps:
        return {"validated": False, "message": "Predictions and ground control points are required."}

    errors_m: list[float] = []
    for pred, gcp in zip(predictions, gcps):
        if pred.get("latitude") is None or gcp.get("latitude") is None:
            continue
        pe, pn = _TO_UTM.transform(float(pred["longitude"]), float(pred["latitude"]))
        ge, gn = _TO_UTM.transform(float(gcp["longitude"]), float(gcp["latitude"]))
        errors_m.append(round(math.hypot(pe - ge, pn - gn), 3))

    if not errors_m:
        return {"validated": False, "message": "No valid prediction/GCP pairs available."}

    mean_err = round(float(np.mean(errors_m)), 3)
    return {
        "validated": True,
        "count": len(errors_m),
        "mean_positional_error_m": mean_err,
        "max_error_m": round(float(np.max(errors_m)), 3),
        "min_error_m": round(float(np.min(errors_m)), 3),
        "std_error_m": round(float(np.std(errors_m)), 3),
        "meets_10m_target": mean_err < 10.0,
        "errors_m": errors_m,
    }
