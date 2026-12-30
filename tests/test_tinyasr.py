import ctypes
import wave
from pathlib import Path

from app.services.tinyasr import TinyASREngine


class FakeFunction:
    def __init__(self, callback):
        self.callback = callback
        self.argtypes = None
        self.restype = None

    def __call__(self, *args):
        return self.callback(*args)


class FakeLibrary:
    def __init__(self):
        self.next_values = [
            b'[{"text":"Xin chao","start":0.1,"end":0.8}]',
            None,
        ]
        self.pushed_samples = 0
        self.tinyasr_load_file = FakeFunction(lambda *args: 101)
        self.tinyasr_set_threads = FakeFunction(lambda *args: None)
        self.tinyasr_file_new = FakeFunction(lambda *args: 202)
        self.tinyasr_file_push = FakeFunction(
            lambda handle, pointer, count: setattr(
                self, "pushed_samples", self.pushed_samples + count
            )
        )
        self.tinyasr_file_finish = FakeFunction(lambda *args: None)
        self.tinyasr_file_next = FakeFunction(
            lambda *args: self.next_values.pop(0) if self.next_values else None
        )
        self.tinyasr_file_free = FakeFunction(lambda *args: None)
        self.tinyasr_free = FakeFunction(lambda *args: None)


def test_tinyasr_streaming_file_adapter(monkeypatch, tmp_path):
    library = FakeLibrary()
    monkeypatch.setattr(ctypes, "CDLL", lambda path: library)
    library_path = tmp_path / "tinyasr.dll"
    model_path = tmp_path / "vi.tzf"
    vad_path = tmp_path / "silero_vad.onnx"
    for path in (library_path, model_path, vad_path):
        path.write_bytes(b"placeholder")

    wav_path = tmp_path / "sample.wav"
    with wave.open(str(wav_path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(16_000)
        audio.writeframes(b"\x01\x00" * 1600)

    engine = TinyASREngine(
        str(library_path),
        str(model_path),
        str(vad_path),
        threads=2,
    )
    try:
        segments = engine.transcribe(wav_path, "vi")
    finally:
        engine.close()

    assert len(segments) == 1
    assert segments[0].text == "Xin chao"
    assert segments[0].start == 0.1
    assert library.pushed_samples == 1600
