"""Pydantic request and response schemas for RESQ-AI API."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    app_name: str
    positioning_system: str
    gps_enabled: bool
    multi_constellation_enabled: bool
    database_ready: bool
    cma_boundary_loaded: bool
    ram_total_gb: float
    ram_available_gb: float


class UploadedFileOut(BaseModel):
    id: int
    filename: str
    safe_filename: str
    file_type: str
    size_bytes: int
    upload_timestamp: str
    processing_status: str
    geographical_area: str | None = None
    is_demo: bool = False


class DetectRequest(BaseModel):
    uploaded_file_id: int
    confidence: float | None = Field(default=None, ge=0.05, le=0.95)
    imgsz: int | None = Field(default=None, ge=128, le=1280)
    use_onnx: bool = False
    is_demo: bool = False


class VideoProcessRequest(BaseModel):
    uploaded_file_id: int
    frame_skip: int = Field(default=5, ge=1, le=60)
    confidence: float | None = Field(default=None, ge=0.05, le=0.95)
    enable_tracking: bool = False
    max_frames: int | None = Field(default=None, ge=1, le=5000)
    is_demo: bool = False


class DetectionOut(BaseModel):
    id: int | None = None
    uploaded_file_id: int | None = None
    frame_index: int = 0
    track_id: int | None = None
    class_name: str
    confidence: float
    bbox: list[float]
    timestamp: str
    latitude: float | None = None
    longitude: float | None = None
    positioning_source: str | None = None
    coordinate_quality: str = "unavailable"
    uncertainty_m: float | None = None
    model_name: str = "yolo11n.pt"
    annotated_url: str | None = None
    geographical_area: str | None = None
    is_demo: bool = False


class DetectionBatchResponse(BaseModel):
    uploaded_file_id: int
    model_name: str
    status: str
    processing_time_ms: float
    total_detections: int
    people_count: int
    vehicle_count: int
    annotated_url: str | None = None
    detections: list[DetectionOut]
    notice: str | None = None


class VideoProcessResponse(BaseModel):
    uploaded_file_id: int
    status: str
    frames_total: int
    frames_processed: int
    frame_skip: int
    processing_time_ms: float
    total_detections: int
    people_detections: int
    vehicle_detections: int
    annotated_video_url: str | None = None
    model_name: str
    notice: str | None = None


class FloodAnalysisRequest(BaseModel):
    uploaded_file_id: int
    reference_file_id: int | None = None
    zone_name: str | None = None
    tile_size: int = Field(default=512, ge=128, le=2048)
    is_demo: bool = False


class FloodAnalysisResponse(BaseModel):
    id: int | None = None
    uploaded_file_id: int
    status: str
    model_name: str
    flooded_pixel_count: int = 0
    total_pixel_count: int = 0
    estimated_area_sqkm: float | None = None
    crs: str | None = None
    spatial_resolution_m: float | None = None
    mask_url: str | None = None
    uncertainty_info: str | None = None
    message: str | None = None
    processing_timestamp: str


class DamageAnalysisRequest(BaseModel):
    pre_disaster_file_id: int | None = None
    post_disaster_file_id: int
    zone_name: str | None = None
    is_demo: bool = False


class DamageAnalysisResponse(BaseModel):
    uploaded_file_id: int
    status: str
    model_name: str
    records: list[dict[str, Any]] = Field(default_factory=list)
    summary: dict[str, int] = Field(default_factory=dict)
    annotated_url: str | None = None
    message: str | None = None
    processing_timestamp: str


class NavICConnectRequest(BaseModel):
    input_mode: str = Field(default="serial")
    serial_port: str = Field(default="")
    baud_rate: int = Field(default=9600, ge=1200, le=921600)


class NavICDataRequest(BaseModel):
    payload: str | dict[str, Any]
    format: str = Field(default="auto")  # auto | nmea | json | csv | rinex
    receiver_id: str = Field(default="navic-rx-01")
    is_historical_sample: bool = Field(default=False)


class NavICStatusResponse(BaseModel):
    connected: bool
    positioning_system: str = "NAVIC_ONLY"
    gps_enabled: bool = False
    multi_constellation_enabled: bool = False
    status_banner: str
    message: str
    input_mode: str
    serial_port: str | None = None
    latest_observation: dict[str, Any] | None = None


class GeoreferenceRequest(BaseModel):
    uploaded_file_id: int
    navic_observation_id: int | None = None
    camera_metadata: dict[str, Any] = Field(default_factory=dict)
    terrain_elevation_m: float = 0.0
    ground_control_points: list[dict[str, Any]] | None = None


class GeoreferenceResponse(BaseModel):
    status: str
    message: str
    georeferenced_count: int = 0
    crs: str = "EPSG:4326"
    mean_uncertainty_m: float | None = None
    gcp_validation: dict[str, Any] | None = None
    detections: list[DetectionOut] = Field(default_factory=list)


class AgentAnalyseRequest(BaseModel):
    zone_name: str | None = None
    uploaded_file_id: int | None = None
    use_llm: bool = False
    weights: dict[str, float] | None = None
    include_demo: bool = False


class AgentAnalyseResponse(BaseModel):
    zone_name: str | None = None
    mode: str
    priority_score: float
    priority_level: str
    factor_scores: dict[str, Any]
    agents: list[dict[str, Any]]
    recommendations: list[str]
    disclaimer: str
    missing_evidence: list[str]
    uncertainty: str
    timestamp: str
