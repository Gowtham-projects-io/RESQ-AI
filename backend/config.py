"""Centralized configuration for RESQ-AI loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Application settings with strict NavIC-only and local resource defaults."""

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "RESQ-AI"
    app_env: str = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_upload_size_mb: int = 200
    sqlite_db_path: str = str(BASE_DIR / "resq_ai.db")

    # Positioning — Strict NavIC only
    positioning_system: str = Field(default="NAVIC_ONLY")
    navic_enabled: bool = Field(default=True)
    gps_enabled: bool = Field(default=False)
    multi_constellation_enabled: bool = Field(default=False)
    navic_input_mode: str = Field(default="serial")
    navic_serial_port: str = Field(default="")
    navic_baud_rate: int = Field(default=9600)
    navic_max_position_age_seconds: int = Field(default=5)

    # Model 1: Ultralytics YOLO11n
    yolo_model_path: str = Field(default=str(BASE_DIR / "models" / "yolo11n.pt"))
    yolo_confidence: float = Field(default=0.25)
    yolo_image_size: int = Field(default=640)
    yolo_device: str = Field(default="cpu")
    yolo_allow_download: bool = Field(default=False)
    yolo_use_onnx: bool = Field(default=False)

    # Model 2: Prithvi-EO 2.0 Flood Segmentation
    prithvi_checkpoint_path: str = Field(default=str(BASE_DIR / "models" / "prithvi_eo_v2_flood.pt"))
    prithvi_device: str = Field(default="cpu")

    # Model 3: xView2 Building Damage
    xview2_checkpoint_path: str = Field(default=str(BASE_DIR / "models" / "xview2_damage.pt"))
    xview2_device: str = Field(default="cpu")

    # Model 4: Optional SAM 2
    sam2_checkpoint_path: str = Field(default=str(BASE_DIR / "models" / "sam2_hiera_tiny.pt"))
    sam2_device: str = Field(default="cpu")

    # Agentic AI (Optional Groq LLM, deterministic fallback always available)
    groq_api_key: str = Field(default="")
    groq_model: str = Field(default="llama-3.1-8b-instant")
    agent_use_llm: bool = Field(default=False)

    # Directories
    upload_dir: Path = Field(default=BASE_DIR / "uploads")
    output_dir: Path = Field(default=BASE_DIR / "outputs")
    data_dir: Path = Field(default=BASE_DIR / "data")
    models_dir: Path = Field(default=BASE_DIR / "models")

    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def resolve_path(self, value: str | Path) -> Path:
        """Resolve relative paths against project BASE_DIR."""
        path = Path(value)
        return path if path.is_absolute() else (BASE_DIR / path).resolve()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings and ensure runtime directories exist."""
    settings = Settings()
    for folder in (settings.upload_dir, settings.output_dir, settings.models_dir, settings.data_dir / "boundaries"):
        folder.mkdir(parents=True, exist_ok=True)
    return settings
