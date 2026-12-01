"""Strict NavIC-only parser and validation tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from backend.navic import parse_navic_payload, validate_navic_observation


def test_navic_valid_nmea_gi_accepted():
    # Valid $GIGGA (NavIC/IRNSS talker) with current timestamp via JSON/NMEA
    now_iso = datetime.now(timezone.utc).isoformat()
    obs = {
        "receiver_id": "navic-test",
        "constellation_source": "NAVIC",
        "latitude": 13.0827,
        "longitude": 80.2707,
        "altitude": 90.0,
        "timestamp": now_iso,
        "positioning_status": "valid",
        "satellites_used": 6,
        "receiver_accuracy": 3.5,
    }
    res = validate_navic_observation(obs)
    assert res["validation_status"] == "valid_navic"
    assert res["rejection_reason"] is None

    # Parse NMEA $GIGGA directly
    nmea_line = "$GIGGA,101500.00,1304.9620,N,08016.2420,E,1,06,1.2,85.0,M,0.0,M,,*78"
    parsed = parse_navic_payload(nmea_line, fmt="nmea")[0]
    assert parsed["constellation_source"] == "NAVIC"
    assert 13.08 < parsed["latitude"] < 13.09
    assert 80.27 < parsed["longitude"] < 80.28


def test_gps_only_input_rejected():
    gps_nmea = "$GPGGA,101500.00,1304.9620,N,08016.2420,E,1,08,0.9,50.0,M,0.0,M,,*6D"
    parsed = parse_navic_payload(gps_nmea, fmt="nmea")[0]
    res = validate_navic_observation(parsed)
    assert res["validation_status"] == "rejected"
    assert "prohibited" in res["rejection_reason"].lower()


def test_multi_constellation_input_rejected():
    gn_nmea = "$GNGGA,101500.00,1304.9620,N,08016.2420,E,1,12,0.8,50.0,M,0.0,M,,*79"
    parsed = parse_navic_payload(gn_nmea, fmt="nmea")[0]
    res = validate_navic_observation(parsed)
    assert res["validation_status"] == "rejected"


def test_stale_navic_position_flagged():
    old_ts = (datetime.now(timezone.utc) - timedelta(seconds=30)).isoformat()
    obs = {
        "receiver_id": "navic-test",
        "constellation_source": "NAVIC",
        "latitude": 13.0827,
        "longitude": 80.2707,
        "altitude": 80.0,
        "timestamp": old_ts,
        "positioning_status": "valid",
    }
    res = validate_navic_observation(obs, max_age_seconds=5, allow_historical=False)
    assert res["validation_status"] == "stale"


def test_invalid_navic_coordinates_and_api_endpoint(client):
    resp = client.post(
        "/api/navic/data",
        json={
            "payload": "$GPGGA,101500.00,1304.9620,N,08016.2420,E,1,08,0.9,50.0,M,0.0,M,,*6D",
            "format": "nmea",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["accepted_count"] == 0
    assert body["rejected_count"] == 1
    assert body["observations"][0]["validation_status"] == "rejected"

    bad_coord = validate_navic_observation({
        "constellation_source": "NAVIC",
        "latitude": 99.0,
        "longitude": 80.27,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "positioning_status": "valid",
    })
    assert bad_coord["validation_status"] == "rejected"
