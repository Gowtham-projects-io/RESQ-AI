"""Explainable rescue priority scoring engine (prototype weights; not an official triage model)."""

from __future__ import annotations

from typing import Any


DEFAULT_WEIGHTS: dict[str, float] = {
    "people_detected": 0.30,
    "flood_severity": 0.25,
    "building_damage": 0.20,
    "road_accessibility": 0.15,
    "facility_proximity": 0.10,
}


def compute_priority_score(
    people_count: int | None,
    flood_area_sqkm: float | None,
    flood_fraction: float | None,
    damage_counts: dict[str, int] | None,
    road_bridges_nearby: int | None,
    nearest_hospital_km: float | None,
    weights: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Compute transparent 0-100 priority score without treating missing evidence as zero risk."""
    w = dict(DEFAULT_WEIGHTS)
    if weights:
        for k, v in weights.items():
            if k in w and float(v) >= 0:
                w[k] = float(v)
    total_w = sum(w.values()) or 1.0
    w = {k: round(v / total_w, 4) for k, v in w.items()}

    missing_evidence: list[str] = []
    factors: dict[str, dict[str, Any]] = {}

    # 1. People detected (30%) — 100 at >= 15 people; missing -> conservative uncertainty floor 50
    if people_count is None:
        p_score = 50.0
        p_note = "No detection run yet; conservative uncertainty score (50/100) assigned instead of zero risk."
        missing_evidence.append("Object detection records for people count")
    else:
        p_score = min(100.0, round((people_count / 15.0) * 100.0, 2))
        p_note = f"{people_count} visual person detections (not confirmed victims)."
    factors["people_detected"] = {"score": p_score, "weight": w["people_detected"], "available": people_count is not None, "detail": p_note}

    # 2. Flood severity (25%)
    if flood_fraction is None and flood_area_sqkm is None:
        f_score = 50.0
        f_note = "Flood segmentation unavailable; conservative uncertainty score (50/100) applied."
        missing_evidence.append("Satellite flood segmentation output")
    else:
        frac_score = (flood_fraction or 0.0) * 100.0
        area_score = min(100.0, ((flood_area_sqkm or 0.0) / 5.0) * 100.0)
        f_score = round(min(100.0, max(frac_score, area_score)), 2)
        f_note = f"Flooded fraction={flood_fraction}, area_sqkm={flood_area_sqkm}."
    factors["flood_severity"] = {"score": f_score, "weight": w["flood_severity"], "available": (flood_fraction is not None or flood_area_sqkm is not None), "detail": f_note}

    # 3. Building damage (20%)
    if not damage_counts or sum(damage_counts.values()) == 0:
        d_score = 50.0
        d_note = "Building damage model results unavailable; conservative uncertainty score (50/100) applied."
        missing_evidence.append("xView2-compatible building damage classifications")
    else:
        weighted_dmg = (
            damage_counts.get("minor-damage", 0) * 25.0
            + damage_counts.get("major-damage", 0) * 70.0
            + damage_counts.get("destroyed", 0) * 100.0
        )
        total_b = max(1, sum(damage_counts.values()))
        d_score = round(min(100.0, weighted_dmg / total_b), 2)
        d_note = f"Damage distribution across {total_b} assessed buildings: {damage_counts}."
    factors["building_damage"] = {"score": d_score, "weight": w["building_damage"], "available": bool(damage_counts and sum(damage_counts.values()) > 0), "detail": d_note}

    # 4. Road accessibility risk (15%) — higher risk when few verified bridges/roads or flood nearby
    if road_bridges_nearby is None:
        r_score = 50.0
        r_note = "Georeferenced NavIC coordinate missing; road accessibility cannot be localized."
        missing_evidence.append("Validated NavIC coordinates for road accessibility check")
    else:
        # Fewer nearby arterial bridges/crossings implies higher isolation risk (0 bridges -> 85, >=5 -> 25)
        r_score = round(max(20.0, 85.0 - road_bridges_nearby * 12.0), 2)
        r_note = f"{road_bridges_nearby} nearby OSM arterial bridges/crossings identified (physical passability unverified)."
    factors["road_accessibility"] = {"score": r_score, "weight": w["road_accessibility"], "available": road_bridges_nearby is not None, "detail": r_note}

    # 5. Proximity to emergency facilities (10%) — further hospital -> higher priority need
    if nearest_hospital_km is None:
        h_score = 50.0
        h_note = "Hospital proximity uncomputed without validated NavIC coordinates."
        missing_evidence.append("NavIC-georeferenced coordinate for hospital distance calculation")
    else:
        h_score = round(min(100.0, (nearest_hospital_km / 10.0) * 100.0), 2)
        h_note = f"Nearest OSM reference hospital is {nearest_hospital_km:.2f} km away (bed availability unverified)."
    factors["facility_proximity"] = {"score": h_score, "weight": w["facility_proximity"], "available": nearest_hospital_km is not None, "detail": h_note}

    overall = round(
        sum(factors[k]["score"] * factors[k]["weight"] for k in factors),
        2,
    )
    if overall >= 70.0:
        level = "HIGH"
    elif overall >= 40.0:
        level = "MEDIUM"
    else:
        level = "LOW"

    available_count = sum(1 for f in factors.values() if f["available"])
    uncertainty = (
        f"Computed from {available_count}/5 observed evidence domains. "
        + ("Missing domains were NOT treated as zero risk (assigned neutral 50/100 uncertainty baseline)." if missing_evidence else "All 5 evidence domains observed.")
    )

    return {
        "priority_score": overall,
        "priority_level": level,
        "factors": factors,
        "missing_evidence": missing_evidence,
        "uncertainty": uncertainty,
        "assumption_notice": "Prototype scoring weights (30/25/20/15/10); not a clinically or officially validated emergency triage model.",
    }
