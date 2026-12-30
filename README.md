# Meeting Intelligence

On-premise meeting transcription and draft minutes for Microsoft Teams. The current MVP foundation includes the API, recording storage, background workers, a native TinyASR adapter and local Ollama extraction.

## Implemented
- FastAPI meeting, recording, job, transcript and draft-minutes APIs.
- SQLAlchemy data model and Alembic initial migration.
- Recording upload with extension/size checks and SHA-256.
- FFmpeg normalization to mono 16 kHz WAV.
- TinyASR v10 C API `ctypes` adapter, pinned build scripts and Vietnamese model setup.
- Celery/Redis transcription and analysis workers with persisted job states.
- Timestamped transcript segment persistence.
- Teams WebVTT parser with speaker-label extraction.
- Local Ollama structured extraction with source-segment ID validation.
- Draft decisions, action items and minutes retrieval APIs.
- GitHub Actions CI across Python 3.10–3.12.

## Not yet production-complete
- Native TinyASR must still be validated with a real Vietnamese recording on the target host.
- Microsoft Graph/Entra ingestion is not implemented; manual upload is the current ingestion path.
- Teams VTT speaker mapping, review UI, DOCX/PDF export and approval history remain open.
- SSO/RBAC, audit, retention, backup/restore and production monitoring remain open.
- Docker image build and SQL Server connectivity must be validated in the target environment.

## Quick start

1. Copy `.env.example` to `.env`.
2. Create and activate a Python virtual environment.
3. Install dependencies: `pip install -e '.[dev]'`.
4. Initialize the database: `alembic upgrade head`.
5. Start Redis and the internal Ollama service if you intend to run background jobs/analysis.
6. Run the API: `uvicorn app.main:app --reload`.
7. Open `/docs`.

SQLite is suitable only for local single-process smoke tests. Use SQL Server 2022 for shared deployment; see [deployment](docs/deployment.md).

To enable Vietnamese transcription, run `scripts/setup_tinyasr.ps1` on Windows or `bash scripts/setup_tinyasr.sh` on Linux. Copy the printed library/model paths into `.env`, then set `ASR_BACKEND=tinyasr`.

## API overview

- `GET /health/live`, `GET /health/ready`
- `POST /api/v1/meetings`
- `GET /api/v1/meetings`
- `GET /api/v1/meetings/{meeting_id}`
- `POST /api/v1/meetings/{meeting_id}/recordings`
- `POST /api/v1/meetings/{meeting_id}/transcribe`
- `GET /api/v1/meetings/{meeting_id}/transcript`
- `POST /api/v1/meetings/{meeting_id}/analyze`
- `GET /api/v1/meetings/{meeting_id}/minutes`
- `GET /api/v1/meetings/{meeting_id}/decisions`
- `GET /api/v1/meetings/{meeting_id}/action-items`
- `GET /api/v1/meetings/jobs/{job_id}`

## Privacy and approval

Audio and transcripts stay in the internal environment. Ollama requests target the configured local service; external AI APIs are not used. AI-generated minutes are saved as `DRAFT` and must be reviewed before official use. Obtain required recording notice/consent and apply internal retention and access policies.

Graph post-meeting artifacts are asynchronous, not live audio. True Teams live audio requires a separately hosted Teams media bot and its own platform/compliance review.
