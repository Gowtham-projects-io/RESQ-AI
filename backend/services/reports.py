"""GeoJSON, CSV, and disaster assessment report generators."""

from __future__ import annotations

import csv
import io
import json
from typing import Any


def detections_to_geojson(
    detections: list[dict[str, Any]],
    floods: list[dict[str, Any]] | None = None,
    damages: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build a valid RFC 7946 GeoJSON FeatureCollection ONLY from records with valid NavIC coordinates."""
    features: list[dict[str, Any]] = []
    skipped_ungeoref = 0

    for det in detections:
        lat = det.get("latitude")
        lon = det.get("longitude")
        if lat is None or lon is None:
            skipped_ungeoref += 1
            continue
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [float(lon), float(lat)]},
            "properties": {
                "record_type": "detection",
                "id": det.get("id"),
                "class_name": det.get("class_name"),
                "confidence": det.get("confidence"),
                "timestamp": det.get("timestamp"),
                "positioning_source": det.get("positioning_source"),
                "coordinate_quality": det.get("coordinate_quality"),
                "uncertainty_m": det.get("uncertainty_m"),
                "model_name": det.get("model_name"),
                "geographical_area": det.get("geographical_area"),
                "is_demo": bool(det.get("is_demo")),
            },
        })

    for dmg in damages or []:
        lat = dmg.get("latitude")
        lon = dmg.get("longitude")
        if lat is None or lon is None:
            continue
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [float(lon), float(lat)]},
            "properties": {
                "record_type": "building_damage",
                "damage_category": dmg.get("damage_category"),
                "confidence": dmg.get("confidence"),
                "coordinate_quality": dmg.get("coordinate_quality"),
                "model_name": dmg.get("model_name"),
            },
        })

    return {
        "type": "FeatureCollection",
        "metadata": {
            "crs": "EPSG:4326",
            "exported_features": len(features),
            "ungeoreferenced_detections_excluded": skipped_ungeoref,
            "flood_analyses_count": len(floods or []),
        },
        "features": features,
    }


def detections_to_csv(detections: list[dict[str, Any]]) -> str:
    """Serialize detection records to CSV preserving null coordinates and quality metadata."""
    output = io.StringIO()
    fieldnames = [
        "id",
        "uploaded_file_id",
        "frame_index",
        "track_id",
        "class_name",
        "confidence",
        "bbox",
        "timestamp",
        "latitude",
        "longitude",
        "positioning_source",
        "coordinate_quality",
        "uncertainty_m",
        "model_name",
        "geographical_area",
        "is_demo",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for det in detections:
        row = {k: det.get(k) for k in fieldnames}
        if isinstance(row["bbox"], list):
            row["bbox"] = json.dumps(row["bbox"])
        writer.writerow(row)
    return output.getvalue()
