"""Explicit model download helper (never invoked automatically without user action)."""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil


MODELS_DIR = Path(__file__).resolve().parent.parent / "models"


def download_yolo11n() -> None:
    """Explicitly download Ultralytics YOLO11n weights into models/yolo11n.pt."""
    from ultralytics import YOLO

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    target = MODELS_DIR / "yolo11n.pt"
    if target.is_file():
        print(f"YOLO11n already exists at {target}")
        return
    model = YOLO("yolo11n.pt")
    src = Path(getattr(model, "ckpt_path", "yolo11n.pt"))
    if src.is_file() and src.resolve() != target.resolve():
        shutil.copy2(src, target)
    print(f"YOLO11n weights ready at {target}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Download optional RESQ-AI pretrained weights.")
    parser.add_argument("--yolo11n", action="store_true", help="Download Ultralytics yolo11n.pt (~6 MB).")
    args = parser.parse_args()
    if args.yolo11n:
        download_yolo11n()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
