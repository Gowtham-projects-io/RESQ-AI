# RESQ-AI Model Setup Guide

All model weights are excluded from Git (`.gitignore`) to keep the repository below 10 MB. Download or stage weights locally into `resq-ai/models/`.

---

## 1. Ultralytics YOLO11n (Object Detection)

- **Repository:** https://github.com/ultralytics/ultralytics
- **Docs:** https://docs.ultralytics.com/
- **Default path:** `models/yolo11n.pt`
- **Explicit download (only when you choose to download):**
  ```bash
  python scripts/download_models.py --yolo11n
  ```
- **CPU Inference Configuration (`.env`):**
  ```env
  YOLO_MODEL_PATH=models/yolo11n.pt
  YOLO_CONFIDENCE=0.25
  YOLO_IMAGE_SIZE=640
  YOLO_DEVICE=cpu
  YOLO_ALLOW_DOWNLOAD=false
  ```
- **Optional ONNX CPU Optimization:** Export once with `YOLO("models/yolo11n.pt").export(format="onnx", imgsz=640)` and set `YOLO_USE_ONNX=true`.
- **Scope Limit:** Standard COCO-pretrained `yolo11n.pt` detects people and vehicles (`person`, `car`, `bus`, `truck`, `motorcycle`, `bicycle`, `boat`) and must NOT be presented as a building damage classifier.

---

## 2. Prithvi-EO 2.0 (Satellite Flood Segmentation)

- **Reference:** IBM/NASA `ibm-nasa-geospatial/Prithvi-EO-2.0-300M` / `Prithvi-EO-2.0-300M-TL-Sen1Floods11` (Hugging Face) via TerraTorch.
- **Expected inputs:** Multi-band GeoTIFF (`2, 3, 4, 6, 12, or 13` bands) matching the checkpoint's training sensor schema (optical HLS/Sentinel-2 vs SAR Sentinel-1 must not be mixed).
- **Target path:** `models/prithvi_eo_v2_flood.pt` (TorchScript or callable `nn.Module` exported from TerraTorch/PyTorch).
- **Colab GPU Recommendation:** On 8 GB RAM CPU laptops, run heavy Prithvi-EO 2.0 fine-tuning or large-scene inference on Google Colab T4/A100 GPU, then export tiled results or a lightweight TorchScript checkpoint.

---

## 3. xView2-Compatible Building Damage Model

- **Categories:** `no-damage`, `minor-damage`, `major-damage`, `destroyed`.
- **Expected inputs:** Pre-disaster and post-disaster image pairs (`6`-channel bitemporal RGB tensor at `512x512`).
- **Target path:** `models/xview2_damage.pt` (TorchScript or callable PyTorch module).
- **Behavior when absent:** Displays `BUILDING DAMAGE MODEL NOT INSTALLED — Compatible pretrained weights or fine-tuning are required.` Never fabricates damage labels.

---

## 4. Optional SAM 2 (Boundary Refinement)

- **Target path:** `models/sam2_hiera_tiny.pt`
- **Role:** Optional prompt-based segmentation refinement only. Loaded lazily on demand; never used as an independent flood or building damage classifier.
