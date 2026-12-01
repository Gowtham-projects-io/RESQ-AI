"""Strict NavIC-only validation service. Never falls back to GPS or multi-constellation."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from backend.config import get_settings


ACCEPTED_NAVIC_SOURCES = {
    "NAVIC",
    "NAVIC_ONLY",
    "IRNSS",
    "IRNSS_ONLY",
    "GI",
    "NAVIC_L5",
    "NAVIC_S",
    "NAVIC_L1",
}

REJECTED_CONSTELLATIONS = {
    "GPS",
    "GP",
    "US_GPS",
    "GLONASS",
    "GL",
    "GALILEO",
    "GA",
    "BEIDOU",
    "BD",
    "GB",
    "QZSS",
    "GQ",
    "MULTI_GNSS",
    "MULTI_GNSS_UNVERIFIED",
    "MULTI_CONSTELLATION",
    "GN",
    "BROWSER_GEOLOCATION",
    "SIMULATED_GPS",
}


def _parse_iso_timestamp(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        normalized = ts.replace("Z", "+00:00")
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


def validate_navic_observation(
    obs: dict[str, Any],
    max_age_seconds: int | None = None,
    allow_historical: bool = False,
) -> dict[str, Any]:
    """Validate an observation strictly against NavIC-only rules.

    Returns a copy of the observation enriched with:
      - validation_status: 'valid_navic' | 'historical_demo_navic' | 'stale' | 'rejected' | 'unverified'
      - rejection_reason: explanatory message if not accepted
      - position_age_s: age in seconds relative to current UTC time
    """
    settings = get_settings()
    if settings.positioning_system != "NAVIC_ONLY" or settings.gps_enabled or settings.multi_constellation_enabled:
        raise RuntimeError("Invalid positioning configuration: system must enforce NAVIC_ONLY with GPS disabled.")

    max_age = max_age_seconds if max_age_seconds is not None else settings.navic_max_position_age_seconds
    source = str(obs.get("constellation_source") or "").strip().upper()
    result = dict(obs)
    result["position_age_s"] = None
    result["rejection_reason"] = None

    # 1. Constellation / source enforcement
    if any(bad == source or bad in source.split("+") or bad in source.split(",") for bad in REJECTED_CONSTELLATIONS):
        result["validation_status"] = "rejected"
        result["rejection_reason"] = (
            f"Rejected positioning source '{source}': GPS, GLONASS, Galileo, BeiDou, QZSS, "
            "browser geolocation, and multi-constellation fixes are prohibited."
        )
        return result

    if source not in ACCEPTED_NAVIC_SOURCES:
        result["validation_status"] = "unverified"
        result["rejection_reason"] = (
            f"Unverified positioning source '{source or 'UNKNOWN'}': receiver did not report verified NavIC-only fix."
        )
        return result

    # 2. Fix status check
    pos_status = str(obs.get("positioning_status") or "").lower()
    if pos_status in {"no_fix", "invalid", "disconnected"}:
        result["validation_status"] = "rejected"
        result["rejection_reason"] = f"Receiver reported non-valid positioning status '{pos_status}'."
        return result

    # 3. Coordinate bounds validation
    lat = obs.get("latitude")
    lon = obs.get("longitude")
    if lat is None or lon is None:
        result["validation_status"] = "rejected"
        result["rejection_reason"] = "Missing latitude or longitude coordinates."
        return result
    try:
        lat_f = float(lat)
        lon_f = float(lon)
    except (TypeError, ValueError):
        result["validation_status"] = "rejected"
        result["rejection_reason"] = "Non-numeric latitude or longitude values."
        return result

    if not (-90.0 <= lat_f <= 90.0 and -180.0 <= lon_f <= 180.0) or (lat_f == 0.0 and lon_f == 0.0):
        result["validation_status"] = "rejected"
        result["rejection_reason"] = f"Invalid coordinate values ({lat_f}, {lon_f})."
        return result

    result["latitude"] = lat_f
    result["longitude"] = lon_f

    # 4. Timestamp & staleness validation
    dt = _parse_iso_timestamp(obs.get("timestamp"))
    if dt is None:
        result["validation_status"] = "rejected"
        result["rejection_reason"] = "Invalid or missing UTC ISO-8601 timestamp."
        return result

    age_s = max(0.0, (datetime.now(timezone.utc) - dt).total_seconds())
    result["position_age_s"] = round(age_s, 3)

    if allow_historical:
        result["validation_status"] = "historical_demo_navic"
        return result

    if age_s > max_age:
        result["validation_status"] = "stale"
        result["rejection_reason"] = (
            f"Stale NavIC observation: age {age_s:.1f}s exceeds limit of {max_age}s."
        )
        return result

    result["validation_status"] = "valid_navic"
    return result
