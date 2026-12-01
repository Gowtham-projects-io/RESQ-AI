"""Five-agent LangGraph workflow with strict anti-fabrication guardrails & deterministic fallback."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from backend.agents.priority import compute_priority_score
from backend.config import get_settings
from backend.geospatial.cma import get_cma_service


class AgentWorkflowState(TypedDict, total=False):
    zone_name: str | None
    detections: list[dict[str, Any]]
    flood_analyses: list[dict[str, Any]]
    damage_records: list[dict[str, Any]]
    navic_observations: list[dict[str, Any]]
    model_statuses: dict[str, Any]
    use_llm: bool
    weights: dict[str, float] | None

    vision_output: dict[str, Any]
    damage_output: dict[str, Any]
    geospatial_output: dict[str, Any]
    priority_output: dict[str, Any]
    response_output: dict[str, Any]
    agent_timeline: list[dict[str, Any]]


def vision_agent(state: AgentWorkflowState) -> AgentWorkflowState:
    """Agent 1: Summarize YOLO11n detections and confidence without assuming victim status."""
    detections = state.get("detections", [])
    people = [d for d in detections if d.get("class_name") == "person"]
    vehicles = [d for d in detections if d.get("class_name") in {"car", "bus", "truck", "motorcycle", "bicycle", "boat"}]
    confs = [float(d["confidence"]) for d in detections if d.get("confidence") is not None]
    mean_conf = round(sum(confs) / len(confs), 4) if confs else None

    missing = []
    if not detections:
        missing.append("No YOLO11n detection records available for the selected scope.")
    ungeoref = sum(1 for d in detections if d.get("latitude") is None or d.get("longitude") is None)
    if ungeoref:
        missing.append(f"{ungeoref} detection(s) lack validated NavIC georeferenced coordinates.")

    output = {
        "agent": "Vision Agent",
        "status": "completed" if detections else "partial_missing_evidence",
        "people_detected": len(people) if detections else None,
        "vehicles_detected": len(vehicles) if detections else None,
        "total_detections": len(detections),
        "mean_confidence": mean_conf,
        "class_breakdown": {
            cls: sum(1 for d in detections if d.get("class_name") == cls)
            for cls in sorted({str(d.get("class_name")) for d in detections})
        },
        "missing_information": missing,
        "uncertainty": (
            "Visual detections from YOLO11n only; detected people are not confirmed distress victims."
            if detections
            else "No imagery processed through YOLO11n yet."
        ),
    }

    timeline = list(state.get("agent_timeline", []))
    timeline.append({
        "agent": "Vision Agent",
        "status": output["status"],
        "input_evidence": f"{len(detections)} detection record(s)",
        "result": f"People: {output['people_detected']}, Vehicles: {output['vehicles_detected']}, Mean Conf: {mean_conf}",
        "uncertainty": output["uncertainty"],
        "missing_information": missing,
        "recommendations": ["Verify visual person detections with field teams before dispatch."],
    })
    return {"vision_output": output, "agent_timeline": timeline}


def damage_assessment_agent(state: AgentWorkflowState) -> AgentWorkflowState:
    """Agent 2: Summarize Prithvi flood segmentation & xView2 building damage honestly."""
    floods = state.get("flood_analyses", [])
    damages = state.get("damage_records", [])
    model_statuses = {m["key"]: m for m in state.get("model_statuses", {}).get("models", [])}

    completed_floods = [f for f in floods if f.get("status") == "completed"]
    total_flood_pixels = sum(int(f.get("flooded_pixel_count") or 0) for f in completed_floods)
    total_pixels = sum(int(f.get("total_pixel_count") or 0) for f in completed_floods)
    areas = [float(f["estimated_area"]) for f in completed_floods if f.get("estimated_area") is not None]
    total_area = round(sum(areas), 4) if areas else None
    flood_fraction = round(total_flood_pixels / total_pixels, 4) if total_pixels > 0 else None

    dmg_counts = {k: 0 for k in ("no-damage", "minor-damage", "major-damage", "destroyed")}
    for r in damages:
        cat = str(r.get("damage_category") or "")
        if cat in dmg_counts:
            dmg_counts[cat] += 1

    missing: list[str] = []
    if not completed_floods:
        f_stat = model_statuses.get("prithvi_flood", {}).get("status", "not_installed")
        missing.append(f"Prithvi-EO 2.0 flood segmentation unavailable (model status: {f_stat}).")
    if not damages:
        d_stat = model_statuses.get("xview2_damage", {}).get("status", "not_installed")
        missing.append(f"xView2 building damage records unavailable (model status: {d_stat}).")

    output = {
        "agent": "Damage Assessment Agent",
        "status": "completed" if (completed_floods or damages) else "partial_missing_evidence",
        "flooded_pixel_count": total_flood_pixels,
        "estimated_flood_area_sqkm": total_area,
        "flood_fraction": flood_fraction,
        "building_damage_counts": dmg_counts if damages else None,
        "missing_information": missing,
        "uncertainty": (
            "Satellite/damage assessment reflects only verified model outputs; uninstalled models yield no synthetic estimates."
        ),
    }

    timeline = list(state.get("agent_timeline", []))
    timeline.append({
        "agent": "Damage Assessment Agent",
        "status": output["status"],
        "input_evidence": f"{len(completed_floods)} flood run(s), {len(damages)} building damage record(s)",
        "result": f"Flood area: {total_area} sq km | Building damage: {dmg_counts if damages else 'Unavailable'}",
        "uncertainty": output["uncertainty"],
        "missing_information": missing,
        "recommendations": (
            ["Prioritize structural inspection where major-damage or destroyed buildings were detected."]
            if damages
            else ["Install compatible Prithvi-EO 2.0 / xView2 checkpoints for automated flood & structural damage scoring."]
        ),
    })
    return {"damage_output": output, "agent_timeline": timeline}


def geospatial_agent(state: AgentWorkflowState) -> AgentWorkflowState:
    """Agent 3: Analyze validated NavIC coordinates against CMA zones & OSM reference facilities."""
    cma = get_cma_service()
    detections = state.get("detections", [])
    navic_obs = [
        n for n in state.get("navic_observations", [])
        if n.get("validation_status") in {"valid_navic", "historical_demo_navic"}
    ]

    valid_coords = [
        (float(d["latitude"]), float(d["longitude"]))
        for d in detections
        if d.get("latitude") is not None and d.get("longitude") is not None
    ]
    if not valid_coords and navic_obs:
        latest = navic_obs[0]
        if latest.get("latitude") is not None and latest.get("longitude") is not None:
            valid_coords = [(float(latest["latitude"]), float(latest["longitude"]))]

    zone_name = state.get("zone_name")
    missing: list[str] = []
    proximity = None
    ref_point = valid_coords[0] if valid_coords else None

    if ref_point is not None:
        proximity = cma.analyze_proximity(ref_point[0], ref_point[1], zone_name=zone_name, limit=5)
        zone_name = proximity.get("zone_name") or zone_name
    else:
        missing.append("No validated NavIC coordinates available (GPS fallback strictly disabled).")

    nearest_hosp_km = None
    bridges_count = None
    if proximity:
        if proximity["nearest_hospitals"]:
            nearest_hosp_km = proximity["nearest_hospitals"][0]["distance_km"]
        bridges_count = len(proximity["nearby_bridges"])

    output = {
        "agent": "Geospatial Agent",
        "status": "completed" if proximity else "partial_missing_evidence",
        "positioning_policy": "NAVIC_ONLY",
        "reference_coordinate": {"latitude": ref_point[0], "longitude": ref_point[1]} if ref_point else None,
        "zone_name": zone_name,
        "in_cma_boundary": proximity["in_cma_boundary"] if proximity else None,
        "nearest_hospitals": proximity["nearest_hospitals"] if proximity else [],
        "nearest_shelters": proximity["nearest_shelters"] if proximity else [],
        "nearby_bridges": proximity["nearby_bridges"] if proximity else [],
        "nearest_hospital_km": nearest_hosp_km,
        "road_bridges_nearby": bridges_count,
        "missing_information": missing,
        "uncertainty": (
            proximity["osm_disclaimer"]
            if proximity
            else "Geospatial proximity unavailable without validated NavIC coordinates."
        ),
    }

    timeline = list(state.get("agent_timeline", []))
    timeline.append({
        "agent": "Geospatial Agent",
        "status": output["status"],
        "input_evidence": f"{len(valid_coords)} NavIC-georeferenced point(s), zone={zone_name or 'Unspecified'}",
        "result": (
            f"Nearest hospital: {nearest_hosp_km} km | Nearby bridges: {bridges_count}"
            if proximity
            else "Awaiting validated NavIC coordinates"
        ),
        "uncertainty": output["uncertainty"],
        "missing_information": missing,
        "recommendations": (
            [f"Verify physical passability of road corridors near {proximity['nearby_bridges'][0]['name']} before routing."]
            if proximity and proximity["nearby_bridges"]
            else ["Connect a NavIC receiver or load verified NavIC logs to compute facility distances."]
        ),
    })
    return {"geospatial_output": output, "agent_timeline": timeline}


def priority_assessment_agent(state: AgentWorkflowState) -> AgentWorkflowState:
    """Agent 4: Calculate transparent weighted priority score (30/25/20/15/10)."""
    vis = state.get("vision_output", {})
    dmg = state.get("damage_output", {})
    geo = state.get("geospatial_output", {})

    scored = compute_priority_score(
        people_count=vis.get("people_detected"),
        flood_area_sqkm=dmg.get("estimated_flood_area_sqkm"),
        flood_fraction=dmg.get("flood_fraction"),
        damage_counts=dmg.get("building_damage_counts"),
        road_bridges_nearby=geo.get("road_bridges_nearby"),
        nearest_hospital_km=geo.get("nearest_hospital_km"),
        weights=state.get("weights"),
    )

    timeline = list(state.get("agent_timeline", []))
    timeline.append({
        "agent": "Priority Assessment Agent",
        "status": "completed",
        "input_evidence": "Vision + Damage + Geospatial structured JSON outputs",
        "result": f"Priority Score: {scored['priority_score']}/100 ({scored['priority_level']})",
        "uncertainty": scored["uncertainty"],
        "missing_information": scored["missing_evidence"],
        "recommendations": [scored["assumption_notice"]],
    })
    return {"priority_output": scored, "agent_timeline": timeline}


def emergency_response_agent(state: AgentWorkflowState) -> AgentWorkflowState:
    """Agent 5: Produce explainable decision-support actions with deterministic fallback."""
    vis = state.get("vision_output", {})
    dmg = state.get("damage_output", {})
    geo = state.get("geospatial_output", {})
    pri = state.get("priority_output", {})

    recommendations: list[str] = []
    people = vis.get("people_detected") or 0
    flood_area = dmg.get("estimated_flood_area_sqkm")
    level = pri.get("priority_level", "MEDIUM")

    if people > 0:
        recommendations.append(
            f"Deploy ground assessment team to verify {people} visually detected person(s) in {geo.get('zone_name') or 'selected CMA zone'}."
        )
    if flood_area is not None and flood_area > 0:
        recommendations.append(
            f"Stage inflatable rescue boats and high-clearance vehicles for ~{flood_area} sq km estimated flooded extent."
        )
    elif level == "HIGH":
        recommendations.append("Escalate situational verification with field reconnaissance and standby rescue vehicle unit.")

    if geo.get("nearest_hospitals"):
        hosp = geo["nearest_hospitals"][0]
        recommendations.append(
            f"Reference medical facility: {hosp['name']} (~{hosp['distance_km']} km); confirm emergency intake capacity directly."
        )
    if geo.get("nearest_shelters"):
        sh = geo["nearest_shelters"][0]
        recommendations.append(
            f"Reference relief shelter: {sh['name']} (~{sh['distance_km']} km); verify operational readiness before evacuating."
        )
    if not recommendations:
        recommendations.append(
            "Insufficient verified field evidence for specific asset dispatch; collect UAV imagery, NavIC coordinates, and satellite flood masks."
        )

    mode = "deterministic"
    settings = get_settings()
    if state.get("use_llm") and settings.groq_api_key:
        try:
            from groq import Groq

            client = Groq(api_key=settings.groq_api_key)
            verified_context = {
                "zone_name": geo.get("zone_name"),
                "priority_score": pri.get("priority_score"),
                "priority_level": level,
                "people_detected": vis.get("people_detected"),
                "vehicles_detected": vis.get("vehicles_detected"),
                "flood_area_sqkm": flood_area,
                "nearest_hospitals": [h["name"] for h in geo.get("nearest_hospitals", [])[:3]],
                "nearest_shelters": [s["name"] for s in geo.get("nearest_shelters", [])[:3]],
                "missing_evidence": pri.get("missing_evidence", []),
            }
            prompt = (
                "You are the RESQ-AI Emergency Response Advisor for Chennai CMA. "
                "Using ONLY the verified JSON facts below, write 3 concise bullet recommendations as decision-support suggestions. "
                "NEVER invent coordinates, detections, hospital capacities, or road closures. "
                f"Verified facts: {json.dumps(verified_context)}"
            )
            resp = client.chat.completions.create(
                model=settings.groq_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=300,
            )
            text = (resp.choices[0].message.content or "").strip()
            if text:
                llm_lines = [ln.lstrip("-•* ").strip() for ln in text.splitlines() if ln.strip()]
                if llm_lines:
                    recommendations = llm_lines[:5]
                    mode = "groq_assisted"
        except Exception:
            mode = "deterministic"

    disclaimer = (
        "AI DECISION-SUPPORT SUGGESTION ONLY — Not an official emergency instruction. "
        "Verify road passability, facility availability, and field safety through authorized disaster authorities."
    )

    output = {
        "agent": "Emergency Response Agent",
        "mode": mode,
        "recommendations": recommendations,
        "disclaimer": disclaimer,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    timeline = list(state.get("agent_timeline", []))
    timeline.append({
        "agent": "Emergency Response Agent",
        "status": "completed",
        "input_evidence": f"Priority {pri.get('priority_score')}/100 ({level}), mode={mode}",
        "result": f"Generated {len(recommendations)} decision-support recommendation(s).",
        "uncertainty": pri.get("uncertainty", ""),
        "missing_information": pri.get("missing_evidence", []),
        "recommendations": recommendations,
    })
    return {"response_output": output, "agent_timeline": timeline}


def build_resq_agent_graph():
    """Compile the 5-agent LangGraph StateGraph."""
    graph = StateGraph(AgentWorkflowState)
    graph.add_node("vision", vision_agent)
    graph.add_node("damage", damage_assessment_agent)
    graph.add_node("geospatial", geospatial_agent)
    graph.add_node("priority", priority_assessment_agent)
    graph.add_node("response", emergency_response_agent)

    graph.add_edge(START, "vision")
    graph.add_edge("vision", "damage")
    graph.add_edge("damage", "geospatial")
    graph.add_edge("geospatial", "priority")
    graph.add_edge("priority", "response")
    graph.add_edge("response", END)
    return graph.compile()


_COMPILED_GRAPH = None


def run_agent_workflow(initial_state: AgentWorkflowState) -> dict[str, Any]:
    """Execute the compiled 5-agent LangGraph workflow and return normalized JSON."""
    global _COMPILED_GRAPH
    if _COMPILED_GRAPH is None:
        _COMPILED_GRAPH = build_resq_agent_graph()

    final_state = _COMPILED_GRAPH.invoke(initial_state)
    pri = final_state.get("priority_output", {})
    resp = final_state.get("response_output", {})
    geo = final_state.get("geospatial_output", {})

    return {
        "zone_name": geo.get("zone_name") or initial_state.get("zone_name"),
        "mode": resp.get("mode", "deterministic"),
        "priority_score": pri.get("priority_score", 0.0),
        "priority_level": pri.get("priority_level", "MEDIUM"),
        "factor_scores": pri.get("factors", {}),
        "agents": final_state.get("agent_timeline", []),
        "recommendations": resp.get("recommendations", []),
        "disclaimer": resp.get("disclaimer", ""),
        "missing_evidence": pri.get("missing_evidence", []),
        "uncertainty": pri.get("uncertainty", ""),
        "timestamp": resp.get("timestamp", datetime.now(timezone.utc).isoformat()),
    }
