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
4. `uvicorn app.main:app --reload`
5. Open `/docs`.

Use SQLite for local smoke tests; use SQL Server 2022 for shared deployment. See `docs/` for architecture, Teams prerequisites, TinyASR integration and security.

Graph post-meeting artifacts are asynchronous, not live audio. True Teams live audio needs a separately hosted media bot. Do not send meeting data to external AI services; require human approval before publishing minutes.
