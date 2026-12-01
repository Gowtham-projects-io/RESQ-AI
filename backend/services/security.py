"""Security utilities for safe file uploads and path containment."""

from __future__ import annotations

import re
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

from backend.config import get_settings


ALLOWED_EXTENSIONS: dict[str, str] = {
    ".jpg": "image",
    ".jpeg": "image",
    ".png": "image",
    ".mp4": "video",
    ".tif": "geotiff",
    ".tiff": "geotiff",
    ".geotiff": "geotiff",
    ".json": "metadata_json",
    ".csv": "metadata_csv",
}


def sanitize_filename(original_name: str) -> tuple[str, str, str]:
    """Validate extension and generate a traversal-safe unique filename."""
    if not original_name:
        raise HTTPException(status_code=400, detail="Uploaded filename is missing.")
    base = Path(original_name).name  # strip any directory traversal segments
    ext = Path(base).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {sorted(ALLOWED_EXTENSIONS.keys())}",
        )
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", Path(base).stem).strip("_") or "upload"
    safe_name = f"{stem[:48]}_{uuid.uuid4().hex[:10]}{ext}"
    return base, safe_name, ALLOWED_EXTENSIONS[ext]


def ensure_within_directory(path: Path, root: Path) -> Path:
    """Prevent path traversal outside designated storage directories."""
    resolved_path = path.resolve()
    resolved_root = root.resolve()
    if resolved_root not in resolved_path.parents and resolved_path != resolved_root:
        raise HTTPException(status_code=403, detail="Access outside allowed directory is forbidden.")
    return resolved_path


async def save_upload_safely(file: UploadFile) -> tuple[str, str, str, Path, int]:
    """Stream-validate file size and save safely inside upload_dir."""
    settings = get_settings()
    orig_name, safe_name, file_type = sanitize_filename(file.filename or "")
    dest = ensure_within_directory(settings.upload_dir / safe_name, settings.upload_dir)

    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    total_bytes = 0
    chunk_size = 1024 * 1024

    try:
        with dest.open("wb") as out:
            while True:
                chunk = await file.read(chunk_size)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > max_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail=f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB.",
                    )
                out.write(chunk)
        if total_bytes == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    except HTTPException:
        if dest.exists():
            dest.unlink(missing_ok=True)
        raise
    finally:
        await file.close()

    return orig_name, safe_name, file_type, dest, total_bytes
