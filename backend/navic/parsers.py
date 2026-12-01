"""Parsers for NavIC receiver protocols (NMEA 0183, RINEX headers, RTCM metadata, JSON, CSV)."""

from __future__ import annotations

import csv
import io
import json
import re
from datetime import datetime, timezone
from typing import Any


# NMEA 0183 Talker IDs:
# GI = NavIC / IRNSS (India) -> ONLY constellation allowed standalone
# GP = US GPS, GL = GLONASS, GA = Galileo, GB/BD = BeiDou, GQ = QZSS, GN = Multi-GNSS
NAVIC_TALKERS = {"GI"}
FORBIDDEN_TALKERS = {
    "GP": "US GPS (GP talker) is strictly prohibited under NAVIC_ONLY policy",
    "GL": "GLONASS (GL talker) is strictly prohibited under NAVIC_ONLY policy",
    "GA": "Galileo (GA talker) is strictly prohibited under NAVIC_ONLY policy",
    "GB": "BeiDou (GB talker) is strictly prohibited under NAVIC_ONLY policy",
    "BD": "BeiDou (BD talker) is strictly prohibited under NAVIC_ONLY policy",
    "GQ": "QZSS (GQ talker) is strictly prohibited under NAVIC_ONLY policy",
}


def _nmea_checksum_valid(sentence: str) -> bool:
    """Verify NMEA 0183 XOR checksum when present."""
    sentence = sentence.strip()
    if "*" not in sentence:
        return True  # Allow checksum-less test sentences while marking if unverified
    body, _, cksum = sentence.partition("*")
    body = body.lstrip("$!")
    expected = 0
    for ch in body:
        expected ^= ord(ch)
    try:
        return expected == int(cksum[:2], 16)
    except ValueError:
        return False


def _dm_to_dd(raw_val: str, hemi: str) -> float | None:
    """Convert NMEA DDMM.MMMM or DDDMM.MMMM to signed decimal degrees."""
    if not raw_val or not hemi:
        return None
    try:
        val = float(raw_val)
    except ValueError:
        return None
    deg = int(val // 100)
    minutes = val - deg * 100
    dd = deg + minutes / 60.0
    if hemi.upper() in {"S", "W"}:
        dd = -dd
    return round(dd, 7)


def parse_nmea_sentence(line: str, receiver_id: str = "navic-rx-01") -> dict[str, Any]:
    """Parse a single NMEA 0183 sentence without assuming generic coordinates are NavIC."""
    clean = line.strip()
    if not clean.startswith("$"):
        raise ValueError("Invalid NMEA 0183 sentence: must start with '$'.")
    if not _nmea_checksum_valid(clean):
        raise ValueError("Invalid NMEA 0183 checksum.")

    body = clean.split("*", 1)[0].lstrip("$")
    fields = body.split(",")
    header = fields[0].upper()
    talker = header[:2]
    sentence_type = header[2:]

    if talker in FORBIDDEN_TALKERS:
        constellation = talker
    elif talker == "GN":
        constellation = "MULTI_GNSS_UNVERIFIED"
    elif talker in NAVIC_TALKERS:
        constellation = "NAVIC"
    else:
        constellation = f"UNKNOWN_{talker}"

    now_iso = datetime.now(timezone.utc).isoformat()
    result: dict[str, Any] = {
        "receiver_id": receiver_id,
        "protocol": "NMEA_0183",
        "sentence_type": sentence_type,
        "talker_id": talker,
        "constellation_source": constellation,
        "latitude": None,
        "longitude": None,
        "altitude": None,
        "timestamp": now_iso,
        "positioning_status": "invalid",
        "satellites_used": 0,
        "receiver_accuracy": None,
        "signal_info": {"talker": talker, "sentence": sentence_type},
        "raw_payload": clean,
    }

    if sentence_type == "GGA" and len(fields) >= 10:
        # $GIGGA,hhmmss.ss,lat,N,lon,E,quality,numSV,HDOP,alt,M,...
        lat = _dm_to_dd(fields[2], fields[3])
        lon = _dm_to_dd(fields[4], fields[5])
        fix_q = fields[6] if len(fields) > 6 else "0"
        sats = int(fields[7]) if len(fields) > 7 and fields[7].isdigit() else 0
        hdop = float(fields[8]) if len(fields) > 8 and fields[8] else None
        alt = float(fields[9]) if len(fields) > 9 and fields[9] else None

        result["latitude"] = lat
        result["longitude"] = lon
        result["altitude"] = alt
        result["satellites_used"] = sats
        result["receiver_accuracy"] = round(hdop * 2.5, 2) if hdop is not None else None
        result["positioning_status"] = "valid" if fix_q in {"1", "2", "4", "5"} else "no_fix"
        result["signal_info"].update({"fix_quality": fix_q, "hdop": hdop, "utc_time_raw": fields[1]})

    elif sentence_type == "RMC" and len(fields) >= 7:
        # $GIRMC,hhmmss.ss,A,lat,N,lon,E,...
        status_char = fields[2].upper() if len(fields) > 2 else "V"
        lat = _dm_to_dd(fields[3], fields[4])
        lon = _dm_to_dd(fields[5], fields[6])
        result["latitude"] = lat
        result["longitude"] = lon
        result["positioning_status"] = "valid" if status_char == "A" else "no_fix"
        result["signal_info"].update({"rmc_status": status_char, "utc_time_raw": fields[1]})

    elif sentence_type in {"GSA", "GSV"}:
        result["positioning_status"] = "constellation_metadata"
        result["signal_info"]["raw_fields"] = fields[1:]
    else:
        raise ValueError(f"Unsupported NMEA sentence type: {header}")

    return result


def parse_rinex_text(text: str, receiver_id: str = "navic-rinex-01") -> dict[str, Any]:
    """Extract constellation and observation summary from a RINEX v3/v4 NavIC header."""
    lines = text.splitlines()
    if not any("RINEX VERSION" in line for line in lines[:5]):
        raise ValueError("Invalid RINEX payload: missing RINEX VERSION / TYPE header.")

    sat_systems: set[str] = set()
    approx_pos: tuple[float, float, float] | None = None
    for line in lines:
        if "RINEX VERSION / TYPE" in line:
            # Column 40 (0-indexed) holds satellite system char in RINEX 3/4: I=IRNSS/NavIC, G=GPS, R=GLONASS, M=Mixed
            sys_char = line[40:41].strip().upper()
            if sys_char:
                sat_systems.add(sys_char)
        if "SYS / # / OBS TYPES" in line and line[:1].strip():
            sat_systems.add(line[:1].upper())
        if "APPROX POSITION XYZ" in line:
            parts = line[:42].split()
            if len(parts) == 3:
                approx_pos = (float(parts[0]), float(parts[1]), float(parts[2]))

    if sat_systems == {"I"}:
        constellation = "NAVIC"
    elif "M" in sat_systems or len(sat_systems) > 1:
        constellation = "MULTI_GNSS_UNVERIFIED"
    elif "G" in sat_systems:
        constellation = "GP"
    elif "R" in sat_systems:
        constellation = "GL"
    elif "E" in sat_systems:
        constellation = "GA"
    elif "C" in sat_systems:
        constellation = "BD"
    else:
        constellation = "UNKNOWN_RINEX"

    return {
        "receiver_id": receiver_id,
        "protocol": "RINEX",
        "constellation_source": constellation,
        "latitude": None,
        "longitude": None,
        "altitude": None,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "positioning_status": "rinex_header_only" if approx_pos is None else "rinex_ecef",
        "satellites_used": 0,
        "receiver_accuracy": None,
        "signal_info": {"rinex_systems": sorted(sat_systems), "approx_ecef_xyz": approx_pos},
        "raw_payload": "\n".join(lines[:15]),
    }


def parse_navic_payload(
    payload: str | dict[str, Any],
    fmt: str = "auto",
    receiver_id: str = "navic-rx-01",
) -> list[dict[str, Any]]:
    """Parse NavIC receiver telemetry from JSON, CSV, NMEA 0183, or RINEX."""
    if isinstance(payload, dict):
        return [{
            "receiver_id": str(payload.get("receiver_id", receiver_id)),
            "protocol": str(payload.get("protocol", "JSON")),
            "constellation_source": str(
                payload.get("constellation_source")
                or payload.get("constellation")
                or payload.get("positioning_source")
                or "UNVERIFIED"
            ).upper(),
            "latitude": payload.get("latitude"),
            "longitude": payload.get("longitude"),
            "altitude": payload.get("altitude"),
            "timestamp": str(payload.get("timestamp") or datetime.now(timezone.utc).isoformat()),
            "positioning_status": str(payload.get("positioning_status", "valid")),
            "satellites_used": int(payload.get("satellites_used") or 0),
            "receiver_accuracy": payload.get("receiver_accuracy"),
            "signal_info": payload.get("signal_info") or {},
            "raw_payload": json.dumps(payload),
        }]

    text = str(payload).strip()
    if not text:
        raise ValueError("Empty NavIC receiver payload.")

    chosen = fmt.lower()
    if chosen == "auto":
        if text.startswith("{") or text.startswith("["):
            chosen = "json"
        elif "RINEX VERSION" in text[:200]:
            chosen = "rinex"
        elif text.lstrip().startswith("$"):
            chosen = "nmea"
        elif "," in text and any(k in text.splitlines()[0].lower() for k in ("latitude", "constellation", "receiver")):
            chosen = "csv"
        elif re.match(r"^\$[A-Z]{5}", text):
            chosen = "nmea"
        else:
            raise ValueError("Unable to detect NavIC payload format. Specify format: nmea, json, csv, or rinex.")

    if chosen == "json":
        parsed = json.loads(text)
        items = parsed if isinstance(parsed, list) else [parsed]
        out = []
        for item in items:
            if not isinstance(item, dict):
                raise ValueError("JSON NavIC payload items must be objects.")
            out.extend(parse_navic_payload(item, fmt="json", receiver_id=receiver_id))
        return out

    if chosen == "csv":
        reader = csv.DictReader(io.StringIO(text))
        rows = []
        for row in reader:
            cleaned: dict[str, Any] = dict(row)
            for key in ("latitude", "longitude", "altitude", "receiver_accuracy"):
                if cleaned.get(key) not in (None, ""):
                    cleaned[key] = float(cleaned[key])
                else:
                    cleaned[key] = None
            if cleaned.get("satellites_used") not in (None, ""):
                cleaned["satellites_used"] = int(float(cleaned["satellites_used"]))
            rows.extend(parse_navic_payload(cleaned, fmt="json", receiver_id=receiver_id))
        if not rows:
            raise ValueError("CSV NavIC payload contains no data rows.")
        return rows

    if chosen == "nmea":
        records = []
        for line in text.splitlines():
            if line.strip().startswith("$"):
                records.append(parse_nmea_sentence(line, receiver_id=receiver_id))
        if not records:
            raise ValueError("No valid NMEA sentences found.")
        return records

    if chosen == "rinex":
        return [parse_rinex_text(text, receiver_id=receiver_id)]

    raise ValueError(f"Unsupported NavIC format: {fmt}")
