from pathlib import Path
class TinyASREngine:
    """Native C API adapter boundary; intentionally fails closed until ABI tests exist."""
    def __init__(self,library_path:str,model_path:str,vad_path:str,threads:int=4):
        paths=(library_path,model_path,vad_path)
        if not all(paths): raise RuntimeError('TinyASR library, model and VAD paths are required')
        if not all(Path(p).exists() for p in paths): raise FileNotFoundError('TinyASR path missing')
        raise NotImplementedError('Implement ctypes against pinned TinyASR C API; see docs/tinyasr-integration.md')
