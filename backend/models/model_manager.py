"""Unified lazy-loading model manager enforcing single-model memory residency for 8 GB RAM."""

from __future__ import annotations

import gc
import sys
import threading
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import psutil


class BaseModelService(ABC):
    """Common interface for all deep learning model services in RESQ-AI."""

    model_key: str = "base"
    display_name: str = "Base Model"
    default_checkpoint_name: str = ""

    def __init__(self) -> None:
        self.status: str = "not_installed"  # installed | not_installed | loading | ready | processing | error
        self.last_error: str | None = None
        self.model: Any = None
        self.checkpoint_path: Path | None = None

    @abstractmethod
    def check_availability(self) -> bool:
        """Check whether required runtime and checkpoint weights exist."""

    @abstractmethod
    def load(self) -> None:
        """Load model weights into memory."""

    def unload(self) -> None:
        """Release model weights and reclaim memory."""
        self.model = None
        gc.collect()
        if "torch" in sys.modules:
            torch = sys.modules["torch"]
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        self.status = "installed" if self.check_availability() else "not_installed"

    def get_status(self) -> dict[str, Any]:
        """Return structured model availability and runtime state."""
        available = self.check_availability()
        if self.model is None and self.status not in {"loading", "processing", "error"}:
            self.status = "installed" if available else "not_installed"
        return {
            "key": self.model_key,
            "name": self.display_name,
            "status": self.status,
            "installed": available,
            "loaded": self.model is not None,
            "checkpoint_path": str(self.checkpoint_path) if self.checkpoint_path else None,
            "last_error": self.last_error,
        }


class ModelManager:
    """Coordinates lazy loading and exclusive memory residency across RESQ-AI models."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._services: dict[str, BaseModelService] = {}
        self._active_key: str | None = None

    def register(self, service: BaseModelService) -> None:
        """Register a model service."""
        with self._lock:
            self._services[service.model_key] = service
            service.check_availability()

    def get(self, key: str) -> BaseModelService:
        """Return a registered service without loading weights."""
        if key not in self._services:
            raise KeyError(f"Unknown model key: {key}")
        return self._services[key]

    def acquire(self, key: str) -> BaseModelService:
        """Ensure only the requested model is loaded in RAM, unloading others first."""
        with self._lock:
            service = self.get(key)
            if self._active_key and self._active_key != key:
                prev = self._services.get(self._active_key)
                if prev is not None and prev.model is not None:
                    prev.unload()
            if service.model is None:
                service.load()
            self._active_key = key
            return service

    def status_all(self) -> dict[str, Any]:
        """Return status for all models plus current system RAM telemetry."""
        vm = psutil.virtual_memory()
        return {
            "active_model": self._active_key,
            "ram_total_gb": round(vm.total / 1e9, 2),
            "ram_available_gb": round(vm.available / 1e9, 2),
            "models": [svc.get_status() for svc in self._services.values()],
        }


_MODEL_MANAGER: ModelManager | None = None


def get_model_manager() -> ModelManager:
    """Return singleton ModelManager populated with all four RESQ-AI model services."""
    global _MODEL_MANAGER
    if _MODEL_MANAGER is None:
        from backend.models.building_damage import BuildingDamageService
        from backend.models.flood_segmentation import FloodSegmentationService
        from backend.models.sam_segmenter import SAM2SegmenterService
        from backend.models.yolo_detector import YOLODetectorService

        mgr = ModelManager()
        mgr.register(YOLODetectorService())
        mgr.register(FloodSegmentationService())
        mgr.register(BuildingDamageService())
        mgr.register(SAM2SegmenterService())
        _MODEL_MANAGER = mgr
    return _MODEL_MANAGER
