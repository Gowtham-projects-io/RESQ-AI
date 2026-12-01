# Licensing & Attribution Review

Open-source availability does not imply unrestricted commercial rights. Review all component licenses before commercial or production deployment:

| Component | License / Terms | Notes |
| --- | --- | --- |
| **Ultralytics & YOLO11n** | **AGPL-3.0** (or Ultralytics Enterprise License) | Network/web applications using AGPL-3.0 Ultralytics code/weights must comply with AGPL-3.0 source disclosure or obtain a commercial license from Ultralytics. |
| **Prithvi-EO 2.0 (IBM/NASA)** | Apache-2.0 (model weights/code) / HLS & Sentinel data terms | Verify downstream fine-tuned flood checkpoint terms (e.g., Sen1Floods11 dataset license). |
| **xView2 Dataset & Weights** | xView2 / DIU Research Terms | Often restricted to non-commercial research/challenge use; verify specific checkpoint license before operational deployment. |
| **SAM 2 (Meta)** | Apache-2.0 | Check specific checkpoint terms if fine-tuned on non-commercial datasets. |
| **FastAPI, React, Vite, Tailwind, Leaflet, Recharts, LangGraph, Pydantic** | MIT / BSD-3-Clause | Permissive open-source licenses with attribution notices. |
| **OpenStreetMap Reference Data** | **ODbL 1.0** | Requires attribution (`© OpenStreetMap contributors`) and share-alike for derived databases. |
| **geoBoundaries IND ADM2** | **CC BY 4.0** | Requires attribution to geoBoundaries / William & Mary geoLab. |
| **Groq API (Optional)** | Commercial API Terms of Service | Usage subject to Groq terms and privacy policies; disabled by default (`AGENT_USE_LLM=false`). |
