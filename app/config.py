from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Meeting Intelligence"
    app_env: str = "development"
    app_version: str = "0.1.0"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./meeting_intelligence.db"
    redis_url: str = "redis://localhost:6379/0"
    storage_root: Path = Path("./data")
    max_upload_bytes: int = 1_073_741_824
    allowed_audio_extensions: str = ".wav,.mp3,.m4a,.mp4,.webm"
    asr_backend: str = "stub"
    tinyasr_library_path: str = ""
    tinyasr_model_path: str = ""
    tinyasr_vad_path: str = ""
    tinyasr_language: str = "vi"
    tinyasr_threads: int = 4
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3.5:4b"
    ollama_timeout_seconds: int = 180
    teams_integration_enabled: bool = False
    teams_tenant_id: str = ""
    teams_client_id: str = ""
    teams_client_secret: str = ""

    @property
    def allowed_extensions(self) -> set[str]:
        return {
            item.strip().lower()
            for item in self.allowed_audio_extensions.split(",")
            if item.strip()
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()
