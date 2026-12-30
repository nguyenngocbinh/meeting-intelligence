import hashlib
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from app.config import get_settings


async def save_upload(meeting_id: str, upload: UploadFile) -> tuple[Path, int, str]:
    settings = get_settings()
    suffix = Path(upload.filename or "").suffix.lower()
    if suffix not in settings.allowed_extensions:
        raise ValueError(f"Unsupported file extension: {suffix or '(none)'}")

    directory = settings.storage_root / "meetings" / meeting_id / "recordings"
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / f"{uuid4().hex}{suffix}"
    digest = hashlib.sha256()
    size = 0
    try:
        with destination.open("wb") as output:
            while chunk := await upload.read(1024 * 1024):
                size += len(chunk)
                if size > settings.max_upload_bytes:
                    raise ValueError("Upload exceeds MAX_UPLOAD_BYTES")
                digest.update(chunk)
                output.write(chunk)
    except Exception:
        destination.unlink(missing_ok=True)
        raise

    if size == 0:
        destination.unlink(missing_ok=True)
        raise ValueError("Uploaded file is empty")
    return destination, size, digest.hexdigest()
