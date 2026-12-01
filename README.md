# RESQ-AI — Agentic AI-Powered Disaster Assessment & Emergency Response Platform

RESQ-AI is an end-to-end disaster assessment and emergency response Progressive Web Application (PWA) built for the **expanded Chennai Metropolitan Area (CMA, ~5,904 km²)**, combining **Ultralytics YOLO11n**, **Prithvi-EO 2.0 flood segmentation**, **xView2-compatible building damage assessment**, **strict NavIC-only positioning**, **Chennai GIS intelligence**, and a **five-agent LangGraph decision-support workflow**.

---

## Key Capabilities

- **One Codebase, Responsive Web & Installable Mobile PWA:** Adaptive layout across desktop (`>1024px`), tablet (`768–1024px`), and mobile (`<768px`) with bottom navigation, secondary drawer, camera upload capture, low-network retry queue, Web App Manifest, and offline fallback.
- **Expanded Chennai CMA Coverage:** Loads verified GIS district & legacy CMDA boundaries (`EPSG:4326` / `EPSG:32644`) across 7 selectable zones plus OpenStreetMap reference hospitals, shelters, and arterial bridges.
- **Strict `NAVIC_ONLY` Positioning:** Supports NMEA 0183 (`$GI*`), RINEX (`I`), JSON, CSV, and serial NavIC receivers. Explicitly rejects GPS (`$GP*`), GLONASS, Galileo, BeiDou, QZSS, multi-constellation (`$GN*`), and browser geolocation—with zero silent fallback.
- **Lazy-Loaded Deep Learning Pipeline (8 GB RAM CPU-Ready):** Single-model RAM residency via `ModelManager`:
  1. **Ultralytics YOLO11n** (`yolo11n.pt`) image & frame-by-frame MP4 video inference (plus optional ONNX Runtime).
  2. **Prithvi-EO 2.0** tiled GeoTIFF flood segmentation adapter.
  3. **xView2-compatible** pre/post-disaster building damage classifier adapter.
  4. **SAM 2** optional prompt-based boundary refiner.
- **Five-Agent LangGraph Workflow:** `Vision` → `Damage Assessment` → `Geospatial` → `Priority Assessment` → `Emergency Response` with explainable weighted scoring (`30/25/20/15/10`), deterministic offline fallback, and optional Groq LLM synthesis.

---

## Quick Start

### 1. Backend Setup
```bash
cd resq-ai
python -m venv .venv
.venv\Scripts\activate      # Windows
pip install -r requirements.txt
copy .env.example .env
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Optional Model Weights
Weights are excluded from Git (`< 10 MB` repo policy). See [docs/MODEL_SETUP.md](docs/MODEL_SETUP.md):
```bash
python scripts/download_models.py --yolo11n
```

### 3. Frontend & PWA Setup
```bash
cd frontend
npm install
npm run dev      # Development server at http://localhost:5173
npm run build    # Production PWA build with Service Worker
```

### 4. GitHub Pages Deployment (Frontend PWA)
This repository includes `.github/workflows/deploy-pages.yml` to build and deploy `frontend/dist` to GitHub Pages automatically on push to `main`.
- In GitHub **Settings → Pages**, set **Source** to **GitHub Actions**.
- Because GitHub Pages serves static frontend assets only, open **Settings** inside the deployed web app to point **FastAPI Backend Endpoint** to your running Python backend (e.g., `http://127.0.0.1:8000` locally or an HTTPS backend host) for YOLO11n inference, NavIC telemetry, and LangGraph agent execution.

### 5. Run Automated Tests
```bash
pytest -v tests/
```

---

## Documentation
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — System, DL, GIS, NavIC, and LangGraph design
- [docs/MODEL_SETUP.md](docs/MODEL_SETUP.md) — YOLO11n, Prithvi-EO 2.0, xView2, SAM 2 setup & Colab GPU guide
- [docs/NAVIC_SETUP.md](docs/NAVIC_SETUP.md) — NavIC hardware integration & strict validation rules
- [docs/CHENNAI_CMA_DATA.md](docs/CHENNAI_CMA_DATA.md) — Official CMA boundary provenance, zones & limitations
- [docs/API.md](docs/API.md) — FastAPI endpoint specification
- [docs/LICENSING.md](docs/LICENSING.md) — AGPL-3.0, Apache-2.0, ODbL, and dataset license notes

## Limitations
- Prototype priority weights (`30/25/20/15/10`) are not an officially validated emergency triage model.
- OpenStreetMap POIs do not confirm live hospital capacity, shelter readiness, or bridge passability.
- Detected people are visual detections only—not confirmed victims.
- Heavy Prithvi-EO 2.0 / xView2 models are unbundled and require external compatible checkpoints (Google Colab GPU recommended for large satellite scenes).
