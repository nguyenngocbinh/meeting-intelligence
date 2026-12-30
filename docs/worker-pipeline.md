# Transcription worker

The API persists the recording and a queued processing job. The explicit transcribe endpoint dispatches the job to Celery. The worker marks the job RUNNING, normalizes media with FFmpeg, calls the configured local ASR adapter, persists transcript text and timestamped segments, and marks the meeting TRANSCRIPT_READY.

Failures are persisted as FAILED with a bounded, sanitized error message. The worker currently fails closed when ASR_BACKEND=stub or when the TinyASR adapter is not implemented. This is intentional: the API must not fabricate a transcript or report a successful transcription without a real engine.

Use Redis as a private broker. Worker concurrency should be limited based on CPU/GPU memory and measured throughput. Do not run multiple transcription jobs for the same recording until idempotency/locking is expanded.
