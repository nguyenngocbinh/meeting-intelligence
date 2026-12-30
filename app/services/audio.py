import shutil,subprocess
from pathlib import Path
def normalize_audio(source:Path,destination:Path)->Path:
    ffmpeg=shutil.which('ffmpeg')
    if not ffmpeg: raise RuntimeError('FFmpeg was not found on PATH')
    destination.parent.mkdir(parents=True,exist_ok=True)
    cmd=[ffmpeg,'-nostdin','-y','-i',str(source),'-vn','-ac','1','-ar','16000','-c:a','pcm_s16le',str(destination)]
    result=subprocess.run(cmd,capture_output=True,text=True,timeout=7200,check=False)
    if result.returncode: raise RuntimeError(f'FFmpeg failed: {result.stderr[-1500:]}')
    return destination
