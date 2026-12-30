# Meeting Intelligence

On-premise meeting transcription and minutes for Microsoft Teams. Initial project scaffold; integrations are added incrementally.

## Current scope
- FastAPI API, SQLAlchemy models, meeting CRUD and recording upload.
- FFmpeg audio normalization helper.
- Celery/Redis worker boundary.
- TinyASR, Microsoft Graph, diarization and Ollama integration contracts documented; these adapters are not yet production-ready.

## Quick start
1. Copy `.env.example` to `.env`.
2. `python -m venv .venv` and activate it.
3. `pip install -e '.[dev]'`
4. `alembic upgrade head`
5. `uvicorn app.main:app --reload`
6. Open `/docs`.

To enable local Vietnamese transcription, run `scripts/setup_tinyasr.ps1` on Windows or `bash scripts/setup_tinyasr.sh` on Linux, then set `ASR_BACKEND=tinyasr` and the three native/model paths in `.env`.

Use SQLite for local smoke tests; use SQL Server 2022 for shared deployment. See `docs/` for architecture, Teams prerequisites, TinyASR integration and security.

Graph post-meeting artifacts are asynchronous, not live audio. True Teams live audio needs a separately hosted media bot. Do not send meeting data to external AI services; require human approval before publishing minutes.
