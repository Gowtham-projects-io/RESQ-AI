"""FastAPI router implementing all RESQ-AI endpoints."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import psutil
from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import JSONResponse, PlainTextResponse

from backend.agents import run_agent_workflow
from backend.config import BASE_DIR, get_settings
from backend.database import get_connection
from backend.geospatial import get_cma_service, georeference_detection, validate_against_gcps
from backend.models import get_model_manager
from backend.navic import get_receiver_manager, parse_navic_payload, validate_navic_observation
from backend.schemas import (
    AgentAnalyseRequest,
    AgentAnalyseResponse,
    DamageAnalysisRequest,
    DamageAnalysisResponse,
    DetectRequest,
    DetectionBatchResponse,
    DetectionOut,
    FloodAnalysisRequest,
    FloodAnalysisResponse,
    GeoreferenceRequest,
    GeoreferenceResponse,
    HealthResponse,
    NavICConnectRequest,
    NavICDataRequest,
    NavICStatusResponse,
    UploadedFileOut,
    VideoProcessRequest,
    VideoProcessResponse,
)
from backend.services.evaluation import (
    evaluate_damage_classification,
    evaluate_detection_predictions,
)
from backend.services.reports import detections_to_csv, detections_to_geojson
from backend.services.security import save_upload_safely


router = APIRouter(prefix="/api", tags=["RESQ-AI"])


def _row_to_detection(row: Any) -> DetectionOut:
    ann_path = row["annotated_path"]
    ann_url = f"/outputs/{Path(ann_path).name}" if ann_path else None
    return DetectionOut(
        id=row["id"],
        uploaded_file_id=row["uploaded_file_id"],
        frame_index=row["frame_index"] or 0,
        track_id=row["track_id"],
        class_name=row["class_name"],
        confidence=row["confidence"],
        bbox=json.loads(row["bbox"]),
        timestamp=row["timestamp"],
        latitude=row["latitude"],
        longitude=row["longitude"],
        positioning_source=row["positioning_source"],
        coordinate_quality=row["coordinate_quality"],
        uncertainty_m=row["uncertainty_m"],
        model_name=row["model_name"],
        annotated_url=ann_url,
        geographical_area=row["geographical_area"],
        is_demo=bool(row["is_demo"]),
    )


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Backend health check reporting NavIC-only configuration, DB, CMA boundary, and RAM."""
    settings = get_settings()
    cma = get_cma_service()
    vm = psutil.virtual_memory()
    db_ready = True
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1").fetchone()
    except Exception:
        db_ready = False

    return HealthResponse(
        status="ok" if db_ready else "degraded",
        app_name=settings.app_name,
        positioning_system=settings.positioning_system,
        gps_enabled=settings.gps_enabled,
        multi_constellation_enabled=settings.multi_constellation_enabled,
        database_ready=db_ready,
        cma_boundary_loaded=cma.is_boundary_loaded(),
        ram_total_gb=round(vm.total / 1e9, 2),
        ram_available_gb=round(vm.available / 1e9, 2),
    )


@router.post("/upload", response_model=UploadedFileOut)
async def upload_file(
    file: UploadFile = File(...),
    geographical_area: str | None = Form(default=None),
    is_demo: bool = Form(default=False),
) -> UploadedFileOut:
    """Validate and securely store uploaded disaster imagery, videos, or metadata."""
    orig_name, safe_name, file_type, dest, size_bytes = await save_upload_safely(file)
    ts = datetime.now(timezone.utc).isoformat()
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO UploadedFiles
                (filename, safe_filename, file_type, file_path, size_bytes, upload_timestamp, processing_status, geographical_area, is_demo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (orig_name, safe_name, file_type, str(dest), size_bytes, ts, "uploaded", geographical_area, int(is_demo)),
        )
        file_id = cur.lastrowid

    return UploadedFileOut(
        id=int(file_id),
        filename=orig_name,
        safe_filename=safe_name,
        file_type=file_type,
        size_bytes=size_bytes,
        upload_timestamp=ts,
        processing_status="uploaded",
        geographical_area=geographical_area,
        is_demo=is_demo,
    )


@router.get("/uploads", response_model=list[UploadedFileOut])
def list_uploads(limit: int = Query(default=50, ge=1, le=200)) -> list[UploadedFileOut]:
    """List uploaded disaster files."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM UploadedFiles ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [
        UploadedFileOut(
            id=r["id"],
            filename=r["filename"],
            safe_filename=r["safe_filename"],
            file_type=r["file_type"],
            size_bytes=r["size_bytes"],
            upload_timestamp=r["upload_timestamp"],
            processing_status=r["processing_status"],
            geographical_area=r["geographical_area"],
            is_demo=bool(r["is_demo"]),
        )
        for r in rows
    ]


@router.post("/detect", response_model=DetectionBatchResponse)
def run_yolo_detection(req: DetectRequest) -> DetectionBatchResponse:
    """Run Ultralytics YOLO11n inference on an uploaded image and persist records."""
    settings = get_settings()
    with get_connection() as conn:
        file_row = conn.execute("SELECT * FROM UploadedFiles WHERE id = ?", (req.uploaded_file_id,)).fetchone()
    if not file_row:
        raise HTTPException(status_code=404, detail="Uploaded file not found.")
    if file_row["file_type"] != "image":
        raise HTTPException(status_code=400, detail="Selected file is not an image (expected JPG/JPEG/PNG).")

    mgr = get_model_manager()
    try:
        detector = mgr.acquire("yolo11n")
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load YOLO11n: {exc}") from exc

    try:
        result = detector.predict_image(
            image_path=Path(file_row["file_path"]),
            output_dir=settings.output_dir,
            conf=req.confidence,
            imgsz=req.imgsz,
            use_onnx=req.use_onnx,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"YOLO11n inference failed: {exc}") from exc

    is_demo_flag = int(req.is_demo or bool(file_row["is_demo"]))
    area = file_row["geographical_area"]
    ann_path_str = str(result["annotated_path"])
    ann_url = f"/outputs/{result['annotated_filename']}"

    saved_detections: list[DetectionOut] = []
    with get_connection() as conn:
        conn.execute("UPDATE UploadedFiles SET processing_status = 'processed' WHERE id = ?", (req.uploaded_file_id,))
        for det in result["detections"]:
            cur = conn.execute(
                """
                INSERT INTO DetectionRecords
                    (uploaded_file_id, frame_index, track_id, class_name, confidence, bbox, timestamp,
                     latitude, longitude, positioning_source, coordinate_quality, uncertainty_m, model_name,
                     annotated_path, geographical_area, is_demo)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    req.uploaded_file_id,
                    det["frame_index"],
                    det["track_id"],
                    det["class_name"],
                    det["confidence"],
                    json.dumps(det["bbox"]),
                    det["timestamp"],
                    None,
                    None,
                    None,
                    "unavailable",
                    None,
                    result["model_name"],
                    ann_path_str,
                    area,
                    is_demo_flag,
                ),
            )
            saved_detections.append(
                DetectionOut(
                    id=int(cur.lastrowid),
                    uploaded_file_id=req.uploaded_file_id,
                    frame_index=det["frame_index"],
                    track_id=det["track_id"],
                    class_name=det["class_name"],
                    confidence=det["confidence"],
                    bbox=det["bbox"],
                    timestamp=det["timestamp"],
                    latitude=None,
                    longitude=None,
                    positioning_source=None,
                    coordinate_quality="unavailable",
                    model_name=result["model_name"],
                    annotated_url=ann_url,
                    geographical_area=area,
                    is_demo=bool(is_demo_flag),
                )
            )

    return DetectionBatchResponse(
        uploaded_file_id=req.uploaded_file_id,
        model_name=result["model_name"],
        status=result["status"],
        processing_time_ms=result["processing_time_ms"],
        total_detections=result["total_detections"],
        people_count=result["people_count"],
        vehicle_count=result["vehicle_count"],
        annotated_url=ann_url,
        detections=saved_detections,
        notice=result["notice"],
    )


@router.post("/process-video", response_model=VideoProcessResponse)
def process_uav_video(req: VideoProcessRequest) -> VideoProcessResponse:
    """Process uploaded MP4 video frame-by-frame using YOLO11n & OpenCV."""
    settings = get_settings()
    with get_connection() as conn:
        file_row = conn.execute("SELECT * FROM UploadedFiles WHERE id = ?", (req.uploaded_file_id,)).fetchone()
    if not file_row:
        raise HTTPException(status_code=404, detail="Uploaded file not found.")
    if file_row["file_type"] != "video":
        raise HTTPException(status_code=400, detail="Selected file is not an MP4 video.")

    mgr = get_model_manager()
    try:
        detector = mgr.acquire("yolo11n")
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    try:
        result = detector.process_video(
            video_path=Path(file_row["file_path"]),
            output_dir=settings.output_dir,
            frame_skip=req.frame_skip,
            conf=req.confidence,
            enable_tracking=req.enable_tracking,
            max_frames=req.max_frames,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Video processing failed: {exc}") from exc

    is_demo_flag = int(req.is_demo or bool(file_row["is_demo"]))
    area = file_row["geographical_area"]
    ann_path_str = str(result["annotated_path"])
    ann_url = f"/outputs/{result['annotated_filename']}"

    with get_connection() as conn:
        conn.execute("UPDATE UploadedFiles SET processing_status = 'processed' WHERE id = ?", (req.uploaded_file_id,))
        for det in result["detections"]:
            conn.execute(
                """
                INSERT INTO DetectionRecords
                    (uploaded_file_id, frame_index, track_id, class_name, confidence, bbox, timestamp,
                     latitude, longitude, positioning_source, coordinate_quality, uncertainty_m, model_name,
                     annotated_path, geographical_area, is_demo)
                VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL, NULL, 'unavailable', NULL, ?, ?, ?, ?)
                """,
                (
                    req.uploaded_file_id,
                    det["frame_index"],
                    det["track_id"],
                    det["class_name"],
                    det["confidence"],
                    json.dumps(det["bbox"]),
                    det["timestamp"],
                    result["model_name"],
                    ann_path_str,
                    area,
                    is_demo_flag,
                ),
            )

    return VideoProcessResponse(
        uploaded_file_id=req.uploaded_file_id,
        status=result["status"],
        frames_total=result["frames_total"],
        frames_processed=result["frames_processed"],
        frame_skip=result["frame_skip"],
        processing_time_ms=result["processing_time_ms"],
        total_detections=result["total_detections"],
        people_detections=result["people_detections"],
        vehicle_detections=result["vehicle_detections"],
        annotated_video_url=ann_url,
        model_name=result["model_name"],
        notice=result["notice"],
    )


@router.post("/flood-analysis", response_model=FloodAnalysisResponse)
def run_flood_analysis(req: FloodAnalysisRequest) -> FloodAnalysisResponse:
    """Run Prithvi-EO 2.0 satellite flood segmentation adapter on uploaded GeoTIFF."""
    settings = get_settings()
    with get_connection() as conn:
        file_row = conn.execute("SELECT * FROM UploadedFiles WHERE id = ?", (req.uploaded_file_id,)).fetchone()
        ref_row = (
            conn.execute("SELECT * FROM UploadedFiles WHERE id = ?", (req.reference_file_id,)).fetchone()
            if req.reference_file_id
            else None
        )
    if not file_row:
        raise HTTPException(status_code=404, detail="Uploaded satellite raster not found.")
    if file_row["file_type"] != "geotiff":
        raise HTTPException(status_code=400, detail="Flood analysis requires a GeoTIFF raster upload.")

    mgr = get_model_manager()
    flood_svc = mgr.get("prithvi_flood")
    if flood_svc.check_availability():
        flood_svc = mgr.acquire("prithvi_flood")

    try:
        res = flood_svc.analyze_flood(
            raster_path=Path(file_row["file_path"]),
            output_dir=settings.output_dir,
            tile_size=req.tile_size,
            reference_path=Path(ref_row["file_path"]) if ref_row else None,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Flood analysis failed: {exc}") from exc

    mask_url = f"/outputs/{res['mask_filename']}" if res.get("mask_filename") else None
    zone = req.zone_name or file_row["geographical_area"]
    is_demo_flag = int(req.is_demo or bool(file_row["is_demo"]))

    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO FloodAnalysis
                (uploaded_file_id, flooded_pixel_count, total_pixel_count, estimated_area, crs,
                 spatial_resolution_m, mask_path, model_name, status, uncertainty_info, geographical_area,
                 processing_timestamp, is_demo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                req.uploaded_file_id,
                res["flooded_pixel_count"],
                res["total_pixel_count"],
                res["estimated_area_sqkm"],
                res["crs"],
                res["spatial_resolution_m"],
                str(res["mask_path"]) if res.get("mask_path") else None,
                res["model_name"],
                res["status"],
                res["uncertainty_info"],
                zone,
                res["processing_timestamp"],
                is_demo_flag,
            ),
        )
        flood_id = int(cur.lastrowid)

    return FloodAnalysisResponse(
        id=flood_id,
        uploaded_file_id=req.uploaded_file_id,
        status=res["status"],
        model_name=res["model_name"],
        flooded_pixel_count=res["flooded_pixel_count"],
        total_pixel_count=res["total_pixel_count"],
        estimated_area_sqkm=res["estimated_area_sqkm"],
        crs=res["crs"],
        spatial_resolution_m=res["spatial_resolution_m"],
        mask_url=mask_url,
        uncertainty_info=res["uncertainty_info"],
        message=res["message"],
        processing_timestamp=res["processing_timestamp"],
    )


@router.post("/damage-analysis", response_model=DamageAnalysisResponse)
def run_damage_analysis(req: DamageAnalysisRequest) -> DamageAnalysisResponse:
    """Assess pre/post-disaster building damage using xView2-compatible pipeline."""
    settings = get_settings()
    with get_connection() as conn:
        post_row = conn.execute("SELECT * FROM UploadedFiles WHERE id = ?", (req.post_disaster_file_id,)).fetchone()
        pre_row = (
            conn.execute("SELECT * FROM UploadedFiles WHERE id = ?", (req.pre_disaster_file_id,)).fetchone()
            if req.pre_disaster_file_id
            else None
        )
    if not post_row:
        raise HTTPException(status_code=404, detail="Post-disaster image not found.")
    if post_row["file_type"] not in {"image", "geotiff"}:
        raise HTTPException(status_code=400, detail="Building damage assessment requires image/GeoTIFF input.")

    mgr = get_model_manager()
    dmg_svc = mgr.get("xview2_damage")
    if dmg_svc.check_availability():
        dmg_svc = mgr.acquire("xview2_damage")

    try:
        res = dmg_svc.assess_damage(
            post_image_path=Path(post_row["file_path"]),
            output_dir=settings.output_dir,
            pre_image_path=Path(pre_row["file_path"]) if pre_row else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    ann_url = f"/outputs/{res['annotated_filename']}" if res.get("annotated_filename") else None
    zone = req.zone_name or post_row["geographical_area"]
    is_demo_flag = int(req.is_demo or bool(post_row["is_demo"]))

    if res["status"] == "completed" and res["records"]:
        with get_connection() as conn:
            for rec in res["records"]:
                conn.execute(
                    """
                    INSERT INTO DamageRecords
                        (uploaded_file_id, building_class, damage_category, confidence, bbox,
                         latitude, longitude, coordinate_quality, model_name, annotated_path,
                         geographical_area, processing_timestamp, is_demo)
                    VALUES (?, ?, ?, ?, ?, NULL, NULL, 'unavailable', ?, ?, ?, ?, ?)
                    """,
                    (
                        req.post_disaster_file_id,
                        rec["building_class"],
                        rec["damage_category"],
                        rec["confidence"],
                        json.dumps(rec["bbox"]),
                        res["model_name"],
                        str(res["annotated_path"]) if res.get("annotated_path") else None,
                        zone,
                        res["processing_timestamp"],
                        is_demo_flag,
                    ),
                )

    return DamageAnalysisResponse(
        uploaded_file_id=req.post_disaster_file_id,
        status=res["status"],
        model_name=res["model_name"],
        records=res["records"],
        summary=res["summary"],
        annotated_url=ann_url,
        message=res["message"],
        processing_timestamp=res["processing_timestamp"],
    )


@router.post("/navic/connect", response_model=NavICStatusResponse)
def connect_navic_receiver(req: NavICConnectRequest) -> NavICStatusResponse:
    """Connect to a compatible NavIC serial receiver (no GPS fallback)."""
    rx = get_receiver_manager()
    status = rx.connect(input_mode=req.input_mode, serial_port=req.serial_port, baud_rate=req.baud_rate)
    return NavICStatusResponse(**status, latest_observation=None)


@router.get("/navic/status", response_model=NavICStatusResponse)
def get_navic_status() -> NavICStatusResponse:
    """Return NavIC receiver status and latest validated observation if present."""
    rx = get_receiver_manager()
    status = rx.status()
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM NavICObservations ORDER BY id DESC LIMIT 1"
        ).fetchone()
    latest = dict(row) if row else None
    return NavICStatusResponse(**status, latest_observation=latest)


@router.post("/navic/data")
def process_navic_data(req: NavICDataRequest) -> dict[str, Any]:
    """Parse and strictly validate NavIC receiver observations; reject GPS & multi-GNSS."""
    try:
        parsed = parse_navic_payload(req.payload, fmt=req.format, receiver_id=req.receiver_id)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid NavIC payload: {exc}") from exc

    validated_records: list[dict[str, Any]] = []
    accepted = 0
    rejected = 0

    with get_connection() as conn:
        for obs in parsed:
            val = validate_navic_observation(obs, allow_historical=req.is_historical_sample)
            if val["validation_status"] in {"valid_navic", "historical_demo_navic"}:
                accepted += 1
            else:
                rejected += 1

            cur = conn.execute(
                """
                INSERT INTO NavICObservations
                    (receiver_id, latitude, longitude, altitude, timestamp, positioning_status,
                     satellites_used, constellation_source, signal_info, receiver_accuracy,
                     position_age_s, validation_status, rejection_reason, raw_payload, is_demo)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    val["receiver_id"],
                    val.get("latitude"),
                    val.get("longitude"),
                    val.get("altitude"),
                    val["timestamp"],
                    val["positioning_status"],
                    val.get("satellites_used", 0),
                    val["constellation_source"],
                    json.dumps(val.get("signal_info") or {}),
                    val.get("receiver_accuracy"),
                    val.get("position_age_s"),
                    val["validation_status"],
                    val.get("rejection_reason"),
                    val.get("raw_payload"),
                    int(req.is_historical_sample),
                ),
            )
            val["id"] = int(cur.lastrowid)
            validated_records.append(val)

    return {
        "accepted_count": accepted,
        "rejected_count": rejected,
        "positioning_system": "NAVIC_ONLY",
        "observations": validated_records,
    }


@router.post("/georeference", response_model=GeoreferenceResponse)
def georeference_detections(req: GeoreferenceRequest) -> GeoreferenceResponse:
    """Compute NavIC-only ground coordinates for detections using camera geometry."""
    with get_connection() as conn:
        det_rows = conn.execute(
            "SELECT * FROM DetectionRecords WHERE uploaded_file_id = ?",
            (req.uploaded_file_id,),
        ).fetchall()
        if not det_rows:
            raise HTTPException(status_code=404, detail="No detections found for the specified uploaded_file_id.")

        if req.navic_observation_id is not None:
            nav_row = conn.execute(
                "SELECT * FROM NavICObservations WHERE id = ?",
                (req.navic_observation_id,),
            ).fetchone()
        else:
            nav_row = conn.execute(
                """
                SELECT * FROM NavICObservations
                WHERE validation_status IN ('valid_navic', 'historical_demo_navic')
                ORDER BY id DESC LIMIT 1
                """
            ).fetchone()

    if not nav_row:
        return GeoreferenceResponse(
            status="unavailable",
            message="GEOREFERENCING UNAVAILABLE\nRequired NavIC or camera metadata is missing.",
            georeferenced_count=0,
            detections=[_row_to_detection(r) for r in det_rows],
        )

    nav_dict = dict(nav_row)
    cma = get_cma_service()
    updated: list[DetectionOut] = []
    uncertainties: list[float] = []

    try:
        with get_connection() as conn:
            for row in det_rows:
                bbox = json.loads(row["bbox"])
                geo = georeference_detection(
                    bbox=bbox,
                    navic_obs=nav_dict,
                    camera_meta=req.camera_metadata,
                    terrain_elevation_m=req.terrain_elevation_m,
                )
                zone = cma.find_zone_for_point(geo["latitude"], geo["longitude"]) or row["geographical_area"]
                conn.execute(
                    """
                    UPDATE DetectionRecords
                    SET latitude = ?, longitude = ?, positioning_source = ?, coordinate_quality = ?,
                        uncertainty_m = ?, geographical_area = ?
                    WHERE id = ?
                    """,
                    (
                        geo["latitude"],
                        geo["longitude"],
                        geo["positioning_source"],
                        geo["coordinate_quality"],
                        geo["uncertainty_m"],
                        zone,
                        row["id"],
                    ),
                )
                uncertainties.append(geo["uncertainty_m"])
                refreshed = conn.execute("SELECT * FROM DetectionRecords WHERE id = ?", (row["id"],)).fetchone()
                updated.append(_row_to_detection(refreshed))
    except ValueError as exc:
        return GeoreferenceResponse(
            status="unavailable",
            message=str(exc),
            georeferenced_count=0,
            detections=[_row_to_detection(r) for r in det_rows],
        )

    gcp_val = None
    if req.ground_control_points:
        gcp_val = validate_against_gcps(
            [{"latitude": d.latitude, "longitude": d.longitude} for d in updated],
            req.ground_control_points,
        )

    return GeoreferenceResponse(
        status="completed",
        message=f"Georeferenced {len(updated)} detection(s) using {nav_dict['validation_status']}.",
        georeferenced_count=len(updated),
        mean_uncertainty_m=round(sum(uncertainties) / max(1, len(uncertainties)), 2),
        gcp_validation=gcp_val,
        detections=updated,
    )


@router.post("/agents/analyse", response_model=AgentAnalyseResponse)
def analyse_with_agents(req: AgentAnalyseRequest) -> AgentAnalyseResponse:
    """Execute the 5-agent LangGraph disaster assessment workflow."""
    with get_connection() as conn:
        det_sql = "SELECT * FROM DetectionRecords WHERE 1=1"
        params: list[Any] = []
        if req.uploaded_file_id is not None:
            det_sql += " AND uploaded_file_id = ?"
            params.append(req.uploaded_file_id)
        if req.zone_name:
            det_sql += " AND (geographical_area = ? OR geographical_area IS NULL)"
            params.append(req.zone_name)
        detections = [dict(r) for r in conn.execute(det_sql, params).fetchall()]

        floods = [dict(r) for r in conn.execute("SELECT * FROM FloodAnalysis ORDER BY id DESC LIMIT 20").fetchall()]
        damages = [dict(r) for r in conn.execute("SELECT * FROM DamageRecords ORDER BY id DESC LIMIT 200").fetchall()]
        navics = [dict(r) for r in conn.execute("SELECT * FROM NavICObservations ORDER BY id DESC LIMIT 10").fetchall()]

    model_statuses = get_model_manager().status_all()
    result = run_agent_workflow({
        "zone_name": req.zone_name,
        "detections": detections,
        "flood_analyses": floods,
        "damage_records": damages,
        "navic_observations": navics,
        "model_statuses": model_statuses,
        "use_llm": req.use_llm,
        "weights": req.weights,
    })

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO ResponseRecommendations
                (location_id, zone_name, priority_score, priority_level, factor_scores,
                 recommendation, supporting_evidence, missing_evidence, agent_trace, mode, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                req.zone_name or "CMA-WIDE",
                result["zone_name"],
                result["priority_score"],
                result["priority_level"],
                json.dumps(result["factor_scores"]),
                "\n".join(result["recommendations"]),
                json.dumps({"detections": len(detections), "floods": len(floods), "damages": len(damages)}),
                json.dumps(result["missing_evidence"]),
                json.dumps(result["agents"]),
                result["mode"],
                result["timestamp"],
            ),
        )

    return AgentAnalyseResponse(**result)


@router.get("/detections", response_model=list[DetectionOut])
def get_detections(
    zone: str | None = Query(default=None),
    class_name: str | None = Query(default=None),
    georeferenced_only: bool = Query(default=False),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[DetectionOut]:
    """Retrieve stored detection records with optional zone, class, and pagination filters."""
    sql = "SELECT * FROM DetectionRecords WHERE 1=1"
    params: list[Any] = []
    if zone:
        sql += " AND geographical_area = ?"
        params.append(zone)
    if class_name:
        sql += " AND class_name = ?"
        params.append(class_name)
    if georeferenced_only:
        sql += " AND latitude IS NOT NULL AND longitude IS NOT NULL"
    sql += " ORDER BY id DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [_row_to_detection(r) for r in rows]


@router.get("/map-data")
def get_map_data(zone: str | None = Query(default=None)) -> dict[str, Any]:
    """Return valid NavIC-georeferenced detections, flood/damage records, and OSM reference layers."""
    cma = get_cma_service()
    osm = cma.load_osm_infrastructure()

    with get_connection() as conn:
        det_sql = "SELECT * FROM DetectionRecords WHERE latitude IS NOT NULL AND longitude IS NOT NULL"
        det_params: list[Any] = []
        if zone:
            det_sql += " AND geographical_area = ?"
            det_params.append(zone)
        dets = [_row_to_detection(r).model_dump() for r in conn.execute(det_sql, det_params).fetchall()]

        nav_row = conn.execute(
            """
            SELECT * FROM NavICObservations
            WHERE validation_status IN ('valid_navic', 'historical_demo_navic')
            ORDER BY id DESC LIMIT 1
            """
        ).fetchone()
        floods = [dict(r) for r in conn.execute("SELECT * FROM FloodAnalysis ORDER BY id DESC LIMIT 20").fetchall()]
        damages = [dict(r) for r in conn.execute("SELECT * FROM DamageRecords WHERE latitude IS NOT NULL AND longitude IS NOT NULL").fetchall()]
        recs = [dict(r) for r in conn.execute("SELECT * FROM ResponseRecommendations ORDER BY id DESC LIMIT 10").fetchall()]

    hospitals = osm.get("hospitals", [])
    shelters = osm.get("shelters", [])
    bridges = osm.get("bridges", [])

    if zone:
        from backend.geospatial.cma import CMA_ZONES

        z_match = next((z for z in CMA_ZONES if z["zone_name"] == zone), None)
        if z_match:
            minx, miny, maxx, maxy = z_match["bbox"]
            hospitals = [h for h in hospitals if minx <= h["longitude"] <= maxx and miny <= h["latitude"] <= maxy]
            shelters = [s for s in shelters if minx <= s["longitude"] <= maxx and miny <= s["latitude"] <= maxy]
            bridges = [b for b in bridges if minx <= b["longitude"] <= maxx and miny <= b["latitude"] <= maxy]

    return {
        "zone": zone,
        "georeferenced_detections": dets,
        "latest_navic_uav": dict(nav_row) if nav_row else None,
        "flood_analyses": floods,
        "georeferenced_damage": damages,
        "recommendations": recs,
        "osm_reference": {
            "hospitals": hospitals,
            "shelters": shelters,
            "bridges": bridges,
            "disclaimer": osm.get("disclaimer", ""),
        },
    }


@router.get("/cma/boundary")
def get_cma_boundary() -> dict[str, Any]:
    """Retrieve official expanded CMA boundary GeoJSON."""
    cma = get_cma_service()
    if not cma.is_boundary_loaded():
        raise HTTPException(status_code=404, detail="Official CMDA boundary dataset not loaded.")
    return cma.get_boundary_geojson()


@router.get("/cma/zones")
def get_cma_zones() -> dict[str, Any]:
    """Retrieve configurable Chennai CMA geographical zones."""
    cma = get_cma_service()
    return {"zones": cma.get_zones()}


@router.get("/reports/geojson")
def export_geojson_report(zone: str | None = Query(default=None)) -> JSONResponse:
    """Export valid NavIC-georeferenced disaster records as GeoJSON."""
    with get_connection() as conn:
        sql = "SELECT * FROM DetectionRecords WHERE 1=1"
        params: list[Any] = []
        if zone:
            sql += " AND geographical_area = ?"
            params.append(zone)
        dets = [dict(r) for r in conn.execute(sql, params).fetchall()]
        floods = [dict(r) for r in conn.execute("SELECT * FROM FloodAnalysis").fetchall()]
        damages = [dict(r) for r in conn.execute("SELECT * FROM DamageRecords").fetchall()]

    payload = detections_to_geojson(dets, floods=floods, damages=damages)
    return JSONResponse(
        content=payload,
        headers={"Content-Disposition": 'attachment; filename="resq_ai_report.geojson"'},
    )


@router.get("/reports/csv")
def export_csv_report(zone: str | None = Query(default=None)) -> PlainTextResponse:
    """Export detection records as CSV."""
    with get_connection() as conn:
        sql = "SELECT * FROM DetectionRecords WHERE 1=1"
        params: list[Any] = []
        if zone:
            sql += " AND geographical_area = ?"
            params.append(zone)
        dets = [dict(r) for r in conn.execute(sql, params).fetchall()]

    csv_text = detections_to_csv(dets)
    return PlainTextResponse(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="resq_ai_detections.csv"'},
    )


@router.get("/reports/assessment")
def get_assessment_report() -> dict[str, Any]:
    """Return full structured disaster assessment summary from SQLite records."""
    with get_connection() as conn:
        files_count = conn.execute("SELECT COUNT(*) FROM UploadedFiles").fetchone()[0]
        total_dets = conn.execute("SELECT COUNT(*) FROM DetectionRecords").fetchone()[0]
        people = conn.execute("SELECT COUNT(*) FROM DetectionRecords WHERE class_name = 'person'").fetchone()[0]
        vehicles = conn.execute(
            "SELECT COUNT(*) FROM DetectionRecords WHERE class_name IN ('car','bus','truck','motorcycle','bicycle','boat')"
        ).fetchone()[0]
        georef_dets = conn.execute(
            "SELECT COUNT(*) FROM DetectionRecords WHERE latitude IS NOT NULL AND longitude IS NOT NULL"
        ).fetchone()[0]
        floods = [dict(r) for r in conn.execute("SELECT * FROM FloodAnalysis ORDER BY id DESC LIMIT 10").fetchall()]
        damages = [dict(r) for r in conn.execute("SELECT * FROM DamageRecords ORDER BY id DESC LIMIT 20").fetchall()]
        recs = [dict(r) for r in conn.execute("SELECT * FROM ResponseRecommendations ORDER BY id DESC LIMIT 10").fetchall()]
        recent_uploads = [dict(r) for r in conn.execute("SELECT id, filename, file_type, processing_status, geographical_area, upload_timestamp, is_demo FROM UploadedFiles ORDER BY id DESC LIMIT 10").fetchall()]

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "uploaded_files": files_count,
            "total_detections": total_dets,
            "people_detected": people,
            "vehicles_detected": vehicles,
            "georeferenced_detections": georef_dets,
            "flood_runs": len(floods),
            "damage_records": len(damages),
            "high_priority_locations": sum(1 for r in recs if r.get("priority_level") == "HIGH"),
        },
        "recent_uploads": recent_uploads,
        "flood_analyses": floods,
        "recommendations": recs,
    }


@router.get("/models/status")
def get_models_status() -> dict[str, Any]:
    """Retrieve status of YOLO11n, Prithvi-EO 2.0, xView2, and optional SAM 2."""
    return get_model_manager().status_all()


@router.post("/evaluate")
def run_model_evaluation(payload: dict[str, Any]) -> dict[str, Any]:
    """Compute real evaluation metrics when ground-truth labels and predictions are supplied."""
    task = payload.get("task", "detection")
    if task == "detection":
        return evaluate_detection_predictions(
            predictions=payload.get("predictions", []),
            ground_truth=payload.get("ground_truth", []),
        )
    if task == "damage":
        return evaluate_damage_classification(
            y_true=payload.get("y_true", []),
            y_pred=payload.get("y_pred", []),
        )
    raise HTTPException(status_code=400, detail="Supported evaluation tasks: detection, damage.")


@router.post("/demo/prepare-sample")
def prepare_demo_sample(zone_name: str = Query(default="South Chennai")) -> dict[str, Any]:
    """Stage a clearly labeled demonstration sample (real reference image + historical NavIC log)."""
    settings = get_settings()
    ref_img = BASE_DIR.parent / "ultralytics-main" / "ultralytics" / "assets" / "bus.jpg"
    if not ref_img.is_file():
        raise HTTPException(status_code=404, detail="Reference asset image not found.")

    dest = settings.upload_dir / "demo_sample_bus.jpg"
    shutil.copy2(ref_img, dest)
    ts = datetime.now(timezone.utc).isoformat()
    size_bytes = dest.stat().st_size

    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO UploadedFiles
                (filename, safe_filename, file_type, file_path, size_bytes, upload_timestamp, processing_status, geographical_area, is_demo)
            VALUES (?, ?, 'image', ?, ?, ?, 'uploaded', ?, 1)
            """,
            ("demo_sample_bus.jpg", "demo_sample_bus.jpg", str(dest), size_bytes, ts, zone_name),
        )
        file_id = int(cur.lastrowid)

    # Historical sample NavIC observation (explicitly marked historical demo, never live)
    sample_navic = {
        "receiver_id": "navic-demo-log-velachery",
        "constellation_source": "NAVIC",
        "latitude": 12.9792,
        "longitude": 80.2185,
        "altitude": 85.0,
        "timestamp": "2025-12-04T08:15:00Z",
        "positioning_status": "valid",
        "satellites_used": 6,
        "receiver_accuracy": 3.2,
        "signal_info": {"band": "L5+S", "note": "Historical demonstration NavIC log (not live positioning)"},
    }
    validated = validate_navic_observation(sample_navic, allow_historical=True)
    with get_connection() as conn:
        nav_cur = conn.execute(
            """
            INSERT INTO NavICObservations
                (receiver_id, latitude, longitude, altitude, timestamp, positioning_status,
                 satellites_used, constellation_source, signal_info, receiver_accuracy,
                 position_age_s, validation_status, rejection_reason, raw_payload, is_demo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                validated["receiver_id"],
                validated["latitude"],
                validated["longitude"],
                validated["altitude"],
                validated["timestamp"],
                validated["positioning_status"],
                validated["satellites_used"],
                validated["constellation_source"],
                json.dumps(validated["signal_info"]),
                validated["receiver_accuracy"],
                validated["position_age_s"],
                validated["validation_status"],
                validated["rejection_reason"],
                json.dumps(sample_navic),
            ),
        )
        nav_id = int(nav_cur.lastrowid)

    return {
        "is_demo": True,
        "uploaded_file_id": file_id,
        "navic_observation_id": nav_id,
        "zone_name": zone_name,
        "message": "Staged clearly labeled historical demonstration image & NavIC sample log. Run YOLO11n inference and georeferencing to process real detections.",
    }
