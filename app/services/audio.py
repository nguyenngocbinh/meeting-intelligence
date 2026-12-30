import shutil
import subprocess
from pathlib import Path


def normalize_audio(source: Path, destination: Path) -> Path:
    """Decode audio/video into mono, 16 kHz, signed 16-bit PCM WAV."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg was not found on PATH")
    destination.parent.mkdir(parents=True, exist_ok=True)
    command = [
        ffmpeg, "-nostdin", "-y", "-i", str(source), "-vn",
        "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(destination),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=7200, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg normalization failed: {result.stderr[-1500:]}")
    return destination
