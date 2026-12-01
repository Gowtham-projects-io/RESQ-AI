"""Geospatial package for RESQ-AI."""

from .cma import CMA_ZONES, CMAGeospatialService, get_cma_service
from .georeference import georeference_detection, validate_against_gcps

__all__ = [
    "CMA_ZONES",
    "CMAGeospatialService",
    "georeference_detection",
    "get_cma_service",
    "validate_against_gcps",
]
