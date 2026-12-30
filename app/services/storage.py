import hashlib
from pathlib import Path
from uuid import uuid4
from fastapi import UploadFile
from app.config import get_settings
async def save_upload(meeting_id:str,upload:UploadFile)->tuple[Path,int,str]:
    cfg=get_settings(); suffix=Path(upload.filename or '').suffix.lower()
    if suffix not in cfg.allowed_extensions: raise ValueError(f'Unsupported file extension: {suffix or "(none)"}')
    folder=cfg.storage_root/'meetings'/meeting_id/'recordings'; folder.mkdir(parents=True,exist_ok=True)
    target=folder/f'{uuid4().hex}{suffix}'; digest=hashlib.sha256(); size=0
    try:
        with target.open('wb') as out:
            while chunk:=await upload.read(1024*1024):
                size+=len(chunk)
                if size>cfg.max_upload_bytes: raise ValueError('Upload exceeds MAX_UPLOAD_BYTES')
                digest.update(chunk); out.write(chunk)
    except Exception:
        target.unlink(missing_ok=True); raise
    if size==0: target.unlink(missing_ok=True); raise ValueError('Uploaded file is empty')
    return target,size,digest.hexdigest()
