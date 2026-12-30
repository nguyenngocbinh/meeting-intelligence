from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
@dataclass
class Segment:
    start:float; end:float; text:str; confidence:float|None=None
class ASREngine(Protocol):
    def transcribe(self,audio_path:Path,language:str)->list[Segment]: ...
class StubASREngine:
    def transcribe(self,audio_path:Path,language:str)->list[Segment]:
        raise RuntimeError('ASR_BACKEND=stub: TinyASR native adapter is not implemented')
def get_asr_engine()->ASREngine:
    from app.config import get_settings
    cfg=get_settings()
    if cfg.asr_backend=='stub': return StubASREngine()
    if cfg.asr_backend=='tinyasr':
        from app.services.tinyasr import TinyASREngine
        return TinyASREngine(cfg.tinyasr_library_path,cfg.tinyasr_model_path,cfg.tinyasr_vad_path,cfg.tinyasr_threads)
    raise ValueError(f'Unsupported ASR_BACKEND: {cfg.asr_backend}')
