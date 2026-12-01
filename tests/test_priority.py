"""Explainable rescue priority scoring tests."""

from __future__ import annotations

from backend.agents.priority import compute_priority_score


def test_priority_score_weights_and_missing_evidence_handling():
    # High scenario with all 5 evidence domains present
    high = compute_priority_score(
        people_count=15,
        flood_area_sqkm=5.0,
        flood_fraction=0.6,
        damage_counts={"destroyed": 3, "major-damage": 2, "minor-damage": 0, "no-damage": 0},
        road_bridges_nearby=0,
        nearest_hospital_km=9.0,
    )
    assert high["priority_level"] == "HIGH"
    assert high["priority_score"] >= 70.0
    assert high["missing_evidence"] == []

    # Missing evidence must NOT be treated as zero risk
    missing = compute_priority_score(
        people_count=None,
        flood_area_sqkm=None,
        flood_fraction=None,
        damage_counts=None,
        road_bridges_nearby=None,
        nearest_hospital_km=None,
    )
    assert missing["priority_score"] == 50.0
    assert missing["priority_level"] == "MEDIUM"
    assert len(missing["missing_evidence"]) == 5
