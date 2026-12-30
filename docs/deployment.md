# Deployment notes

## Development

Use SQLite only for a single-process local smoke test:

```powershell
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

Redis is required for background transcription and analysis jobs. Ollama must be reachable at `OLLAMA_BASE_URL` with the configured model already pulled.

## Shared deployment

Use SQL Server 2022 as the shared database. Do not use the default SQLite URL with Docker Compose: the API, migration and worker containers would otherwise have separate ephemeral database files.

Example SQLAlchemy URL (URL-encode credentials and keep them in a secret store):

```text
mssql+pyodbc://mi_user:REDACTED@sql-host:1433/MeetingIntelligence?driver=ODBC+Driver+18+for+SQL+Server&Encrypt=yes&TrustServerCertificate=no
```

Install Microsoft ODBC Driver 18 on Windows hosts. The Docker image installs the Linux ODBC Driver 18 package. Confirm firewall access from API, migration and worker containers to SQL Server.

## Docker Compose

1. Set `DATABASE_URL` to the SQL Server URL in `.env`.
2. Set the internal Ollama URL and model name.
3. Build or provision the uncompressed TinyASR Vietnamese files `./models/vi.tzf` and `./models/silero_vad.onnx`.
4. In `.env`, configure `ASR_BACKEND=tinyasr`, `TINYASR_LIBRARY_PATH=/usr/local/lib/libtinyasr.so`, `TINYASR_MODEL_PATH=/app/models/vi.tzf` and `TINYASR_VAD_PATH=/app/models/silero_vad.onnx`.
5. Run:

```bash
docker compose build
docker compose up -d
docker compose ps
docker compose logs -f api worker migrate
```

The one-shot `migrate` service runs Alembic before the API and worker start. The Docker image compiles the pinned TinyASR shared library; the model files remain mounted from the host and are not copied into the image. API port 8000 binds to loopback; put an approved TLS reverse proxy in front of it rather than exposing the container port directly.

The image build downloads the pinned TinyASR source and requires network access to GitHub, Rust crates/build tooling and package repositories. For a restricted bank network, build the image in an approved connected build environment, scan it, then transfer the signed image through the organization's software delivery process.

## Storage and operations

- Mount `./data` on persistent encrypted storage shared by API and worker.
- Mount `./models` read-only into API and worker containers.
- Keep Redis and SQL Server private; do not publish their ports.
- Start with Celery concurrency 1 and increase only after measuring memory and throughput.
- Back up SQL Server and the recording storage independently; define retention and secure deletion with data owners.
- Use non-sensitive audio fixtures for validation. Do not upload confidential meeting recordings to public test services.
