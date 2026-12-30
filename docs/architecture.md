# Architecture

The first iteration ingests post-meeting Teams artifacts via Graph or accepts manual upload. It stores original media and SHA-256, normalizes media to mono 16 kHz WAV with FFmpeg, runs TinyASR in a background worker, preserves timestamps, prefers Teams VTT speaker labels and uses diarization only as an evaluated fallback. The LLM processes bounded transcript chunks and every decision/action item must cite source segment IDs. Minutes remain drafts until a human approves them.

Each stage is independently retryable and idempotent. Export failures must not trigger repeated transcription. Graph artifacts are asynchronous and do not provide live meeting audio.
