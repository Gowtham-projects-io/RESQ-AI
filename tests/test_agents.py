"""Five-agent LangGraph workflow & deterministic fallback tests."""

from __future__ import annotations


def test_five_agent_workflow_execution(client):
    resp = client.post(
        "/api/agents/analyse",
        json={"zone_name": "South Chennai", "use_llm": False},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["mode"] == "deterministic"
    assert len(body["agents"]) == 5
    agent_names = [a["agent"] for a in body["agents"]]
    assert agent_names == [
        "Vision Agent",
        "Damage Assessment Agent",
        "Geospatial Agent",
        "Priority Assessment Agent",
        "Emergency Response Agent",
    ]
    assert "decision-support" in body["disclaimer"].lower()
