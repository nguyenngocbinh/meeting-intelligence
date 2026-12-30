import array
import ctypes
import json
import sys
import wave
from pathlib import Path

from app.services.asr import Segment


class TinyASREngine:
    """ctypes adapter for dkaraush/tinyasr C API v10."""

    SAMPLE_RATE = 16_000
    CHUNK_SECONDS = 10

    def __init__(
        self,
        library_path: str,
        model_path: str,
        vad_path: str,
        threads: int = 4,
    ):
        paths = [library_path, model_path, vad_path]
        if not all(paths):
            raise RuntimeError("TinyASR library, uncompressed TZF model and VAD paths are required")
        if not all(Path(path).is_file() for path in paths):
            raise FileNotFoundError("TinyASR library, model or VAD file is missing")

        self._library = ctypes.CDLL(str(Path(library_path).resolve()))
        self._configure_signatures()
        error = ctypes.create_string_buffer(1024)
        self._models = self._library.tinyasr_load_file(
            str(Path(model_path).resolve()).encode(),
            str(Path(vad_path).resolve()).encode(),
            error,
            len(error),
        )
        if not self._models:
            raise RuntimeError(error.value.decode("utf-8", errors="replace") or "TinyASR model load failed")
        self._library.tinyasr_set_threads(self._models, max(1, int(threads)))

    def _configure_signatures(self) -> None:
        lib = self._library
        lib.tinyasr_load_file.argtypes = [
            ctypes.c_char_p,
            ctypes.c_char_p,
            ctypes.c_char_p,
            ctypes.c_size_t,
        ]
        lib.tinyasr_load_file.restype = ctypes.c_void_p
        lib.tinyasr_set_threads.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        lib.tinyasr_set_threads.restype = None
        lib.tinyasr_file_new.argtypes = [
            ctypes.c_void_p,
            ctypes.c_char_p,
            ctypes.c_uint32,
            ctypes.c_char_p,
            ctypes.c_size_t,
        ]
        lib.tinyasr_file_new.restype = ctypes.c_void_p
        lib.tinyasr_file_push.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_float),
            ctypes.c_size_t,
        ]
        lib.tinyasr_file_push.restype = None
        lib.tinyasr_file_finish.argtypes = [ctypes.c_void_p]
        lib.tinyasr_file_finish.restype = None
        lib.tinyasr_file_next.argtypes = [ctypes.c_void_p]
        lib.tinyasr_file_next.restype = ctypes.c_char_p
        lib.tinyasr_file_free.argtypes = [ctypes.c_void_p]
        lib.tinyasr_file_free.restype = None
        lib.tinyasr_free.argtypes = [ctypes.c_void_p]
        lib.tinyasr_free.restype = None

    @staticmethod
    def _decode_results(raw: bytes | None) -> list[Segment]:
        if not raw:
            return []
        payload = json.loads(raw.decode("utf-8"))
        if isinstance(payload, dict):
            payload = [payload]
        segments = []
        for item in payload:
            text = str(item.get("text", "")).strip()
            if not text:
                continue
            start = float(item["start"])
            end = float(item["end"])
            if start < 0 or end < start:
                raise ValueError("TinyASR returned invalid timestamps")
            segments.append(Segment(start=start, end=end, text=text))
        return segments

    def _drain(self, file_handle: ctypes.c_void_p) -> list[Segment]:
        results = []
        while True:
            raw = self._library.tinyasr_file_next(file_handle)
            if raw is None:
                return results
            results.extend(self._decode_results(raw))

    def transcribe(self, audio_path: Path, language: str) -> list[Segment]:
        output: list[Segment] = []
        error = ctypes.create_string_buffer(1024)
        file_handle = self._library.tinyasr_file_new(
            self._models,
            language.encode("ascii"),
            0,
            error,
            len(error),
        )
        if not file_handle:
            raise RuntimeError(
                error.value.decode("utf-8", errors="replace") or "TinyASR file handle creation failed"
            )

        try:
            with wave.open(str(audio_path), "rb") as audio:
                if (
                    audio.getnchannels() != 1
                    or audio.getsampwidth() != 2
                    or audio.getframerate() != self.SAMPLE_RATE
                    or audio.getcomptype() != "NONE"
                ):
                    raise ValueError("TinyASR input must be mono 16 kHz signed 16-bit PCM WAV")

                frames_per_chunk = self.SAMPLE_RATE * self.CHUNK_SECONDS
                while pcm_bytes := audio.readframes(frames_per_chunk):
                    samples = array.array("h")
                    samples.frombytes(pcm_bytes)
                    if sys.byteorder != "little":
                        samples.byteswap()
                    floats = array.array("f", (sample / 32768.0 for sample in samples))
                    pointer = ctypes.cast(
                        ctypes.c_void_p(floats.buffer_info()[0]),
                        ctypes.POINTER(ctypes.c_float),
                    )
                    self._library.tinyasr_file_push(file_handle, pointer, len(floats))
                    output.extend(self._drain(file_handle))

            self._library.tinyasr_file_finish(file_handle)
            output.extend(self._drain(file_handle))
            return output
        finally:
            self._library.tinyasr_file_free(file_handle)

    def close(self) -> None:
        if getattr(self, "_models", None):
            self._library.tinyasr_free(self._models)
            self._models = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
