# RESQ-AI REST API Reference

Base URL: `http://127.0.0.1:8000` (Interactive OpenAPI docs at `/docs`).

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Backend health, positioning policy (`NAVIC_ONLY`), DB, CMA boundary, RAM |
| `POST` | `/api/upload` | Multipart upload (`JPG/JPEG/PNG/MP4/GeoTIFF/JSON/CSV`) with zone & demo tag |
| `GET` | `/api/uploads` | List uploaded files |
| `POST` | `/api/detect` | Run YOLO11n inference on uploaded image |
| `POST` | `/api/process-video` | Run frame-by-frame YOLO11n MP4 inference with frame skipping & optional tracking |
| `POST` | `/api/flood-analysis` | Run tiled GeoTIFF flood segmentation adapter |
| `POST` | `/api/damage-analysis` | Run pre/post building damage assessment adapter |
| `POST` | `/api/georeference` | Compute NavIC + camera ray-ground coordinates & optional GCP validation |
| `POST` | `/api/navic/connect` | Connect physical serial NavIC receiver |
| `GET` | `/api/navic/status` | Retrieve NavIC connection banner & latest observation |
| `POST` | `/api/navic/data` | Parse & strictly validate NMEA/RINEX/JSON/CSV NavIC observations |
| `POST` | `/api/agents/analyse` | Execute 5-agent LangGraph workflow & store priority recommendation |
| `GET` | `/api/detections` | Filterable & paginated detection records (`zone`, `class_name`, `georeferenced_only`) |
| `GET` | `/api/map-data` | Valid georeferenced detections + OSM reference hospitals/shelters/bridges |
| `GET` | `/api/cma/boundary` | Official Chennai CMA boundary GeoJSON |
| `GET` | `/api/cma/zones` | Configurable 7 CMA geographical zones |
| `GET` | `/api/reports/geojson` | Download GeoJSON (`FeatureCollection` of valid NavIC-georeferenced points) |
| `GET` | `/api/reports/csv` | Download structured CSV of all detections |
| `GET` | `/api/reports/assessment` | Summary JSON disaster assessment report |
| `GET` | `/api/models/status` | Availability & memory status of all 4 models |
| `POST` | `/api/evaluate` | Real evaluation metrics (detection / damage) against ground truth |
| `POST` | `/api/demo/prepare-sample` | Stage labeled historical demonstration image & NavIC sample log |
