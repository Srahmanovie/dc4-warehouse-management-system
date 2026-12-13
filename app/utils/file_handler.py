import os
import uuid
import shutil
from pathlib import Path
from typing import Optional
from PIL import Image
from app.config import settings


def save_upload_file(file_content: bytes, filename: str, subdir: str = "") -> tuple[str, str]:
    """Save uploaded file and return (file_path, file_url)."""
    ext = Path(filename).suffix.lower().lstrip(".")
    if ext not in settings.allowed_extensions:
        raise ValueError(f"File type not allowed: {ext}")

    unique_name = f"{uuid.uuid4().hex}.{ext}"
    save_dir = settings.upload_dir / subdir
    save_dir.mkdir(parents=True, exist_ok=True)

    file_path = save_dir / unique_name
    with open(file_path, "wb") as f:
        f.write(file_content)

    # Verify it's a valid image
    try:
        with Image.open(file_path) as img:
            img.verify()
    except Exception:
        file_path.unlink(missing_ok=True)
        raise ValueError("Invalid image file")

    file_url = f"/uploads/{subdir}/{unique_name}" if subdir else f"/uploads/{unique_name}"
    return str(file_path), file_url


def delete_file(file_path: str) -> bool:
    """Delete a file."""
    try:
        Path(file_path).unlink(missing_ok=True)
        return True
    except Exception:
        return False


def validate_image_file(file_path: str) -> bool:
    """Validate that a file is a valid image."""
    try:
        with Image.open(file_path) as img:
            img.verify()
        return True
    except Exception:
        return False


def get_file_size(file_path: str) -> int:
    """Get file size in bytes."""
    try:
        return Path(file_path).stat().st_size
    except Exception:
        return 0