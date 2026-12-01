# RESQ-AI System Architecture

## 1. High-Level Architecture
RESQ-AI unifies desktop web browsers and mobile PWA clients (`frontend/`) against a single FastAPI + SQLite backend (`backend/`):
- **Frontend PWA:** React 18, Vite, Tailwind CSS, React Router, Leaflet, Recharts, `vite-plugin-pwa`. Adapts across `>1024px` (fixed sidebar), `768–1024px` (collapsible drawer), and `<768px` (bottom tab bar + secondary drawer).
- **Backend API:** FastAPI + Pydantic v2 + SQLite (`resq_ai.db`) with strict path-traversal containment and file size/extension validation.

## 2. Deep Learning & Memory Management (`backend/models/`)
- `ModelManager` enforces **single-model residency** in RAM (critical for 7.78 GB RAM / CPU-only laptops), calling `gc.collect()` before loading another model.
- `YOLODetectorService`: Real Ultralytics `yolo11n.pt` image & frame-by-frame MP4 inference (`imgsz=640`, optional ONNX Runtime).
- `FloodSegmentationService`: Tiled GeoTIFF adapter (`rasterio` band/CRS/resolution check, metric area only when CRS & resolution are valid).
- `BuildingDamageService`: Pre/post-disaster xView2-compatible 4-class damage adapter.
- `SAM2SegmenterService`: Optional lazy-loaded boundary refinement.

## 3. NavIC-Only & Camera Georeferencing (`backend/navic/`, `backend/geospatial/`)
- Parses NMEA 0183 (`$GIGGA`/`$GIRMC`), RINEX (`I`), JSON, CSV. Rejects GPS (`$GP*`), GLONASS, Galileo, BeiDou, QZSS, and unverified `$GN*` fixes.
- Pinhole + radial distortion (`k1`/`k2`) + 3D ZYX attitude rotation (`roll`, `pitch`, `yaw`) + ENU antenna offset + ray-ground intersection projected in `EPSG:32644` and transformed to `EPSG:4326`. Fails cleanly with `GEOREFERENCING UNAVAILABLE` when metadata is missing.

## 4. Five-Agent LangGraph Workflow (`backend/agents/`)
`START -> Vision Agent -> Damage Assessment Agent -> Geospatial Agent -> Priority Assessment Agent -> Emergency Response Agent -> END`
- Structured `TypedDict` state passes verified counts, flood metrics, NavIC coordinates, and OSM distances.
- Transparent prototype scoring: People (`30%`), Flood (`25%`), Building Damage (`20%`), Road Access (`15%`), Facility Proximity (`10%`). Missing domains receive neutral uncertainty (`50/100`), never zero risk.
- Deterministic rule-based response always runs when `GROQ_API_KEY` is absent or disabled.
