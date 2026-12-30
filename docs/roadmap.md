# Roadmap

## M1 — Foundation and local transcription
- [x] FastAPI API, SQLAlchemy entities, recording upload and SHA-256.
- [x] FFmpeg normalization to mono 16 kHz PCM WAV.
- [x] TinyASR v10 ctypes adapter and pinned native build/model setup scripts.
- [x] Celery transcription worker with job state, error persistence and transcript segment persistence.
- [x] Alembic initial schema migration and SQLite migration CI.
- [x] Teams VTT parser with speaker label extraction.
- [ ] Validate native TinyASR DLL/shared library on the target Windows/Linux host with real Vietnamese audio.
- [ ] Validate schema and ODBC connectivity against the target SQL Server 2022 instance.
- [ ] Transcript review UI and speaker-to-participant mapping.

## M2 — Teams ingestion and meeting intelligence
- [ ] Entra application and tenant admin approval for least-privilege Microsoft Graph access.
- [ ] Graph polling and secure recording/VTT download.
- [x] Local Ollama structured extraction with source-segment validation.
- [x] Draft minutes, decision and action-item persistence APIs.
- [ ] VTT speaker mapping into transcript segments.
- [ ] Editable minutes UI, DOCX/PDF export and approval history.
- [ ] Validate Vietnamese extraction quality with a reviewed internal test set.

## M3 — Realtime and production hardening
- [ ] Live workspace; separately evaluate Teams real-time media bot prerequisites.
- [ ] Enterprise SSO/RBAC, audit, retention and encryption.
- [ ] Monitoring, load tests, backup/restore and operations runbook.

Acceptance metrics: WER/CER, speaker attribution accuracy, decision/action-item precision and recall, throughput, memory use and retry rate. Do not mark native ASR or model quality as production-ready until measured on approved test recordings.
