from pathlib import Path

from sqlalchemy import select

from app.config import get_settings
from app.database import SessionLocal
from app.models import (
    JobStatus,
    Meeting,
    MeetingStatus,
    ProcessingJob,
    Recording,
    Transcript,
    TranscriptSegment,
)
from app.services.asr import get_asr_engine
from app.services.audio import normalize_audio
from app.worker.celery_app import celery_app


@celery_app.task(bind=True, name="meeting.transcribe", max_retries=2)
def transcribe_recording(self, job_id: str, recording_id: str) -> dict:
    """Run one recording through FFmpeg and the configured local ASR engine."""
    db = SessionLocal()
    normalized_path: Path | None = None
    try:
        job = db.get(ProcessingJob, job_id)
        recording = db.get(Recording, recording_id)
        if job is None or recording is None:
            raise ValueError("Processing job or recording was not found")
        if job.status == JobStatus.SUCCEEDED:
            return {"job_id": job_id, "status": job.status.value}

        meeting = db.get(Meeting, recording.meeting_id)
        if meeting is None or job.meeting_id != recording.meeting_id:
            raise ValueError("Job, recording and meeting do not match")

        job.status = JobStatus.RUNNING
        job.error_message = None
        meeting.status = MeetingStatus.AUDIO_PROCESSING
        db.commit()

        settings = get_settings()
        source = Path(recording.storage_path)
        if not source.is_file():
            raise FileNotFoundError("Recording file is missing from storage")
        normalized_path = (
            settings.storage_root
            / "meetings"
            / meeting.id
            / "normalized"
            / f"{recording.id}.wav"
        )
        normalize_audio(source, normalized_path)

        meeting.status = MeetingStatus.STT_PROCESSING
        db.commit()
        engine = get_asr_engine()
        segments = engine.transcribe(normalized_path, settings.tinyasr_language)

        transcript = Transcript(
            meeting_id=meeting.id,
            language=settings.tinyasr_language,
            engine=settings.asr_backend,
            text="\n".join(segment.text for segment in segments),
        )
        db.add(transcript)
        db.flush()
        for segment in segments:
            if segment.start < 0 or segment.end < segment.start:
                raise ValueError("ASR returned invalid segment timestamps")
            db.add(
                TranscriptSegment(
                    transcript_id=transcript.id,
                    start_seconds=segment.start,
                    end_seconds=segment.end,
                    text=segment.text,
                    confidence=segment.confidence,
                )
            )

        job.status = JobStatus.SUCCEEDED
        meeting.status = MeetingStatus.TRANSCRIPT_READY
        db.commit()
        return {"job_id": job_id, "status": JobStatus.SUCCEEDED.value}
    except Exception as exc:
        db.rollback()
        job = db.get(ProcessingJob, job_id)
        if job is not None:
            job.status = JobStatus.FAILED
            # Avoid storing local paths, credentials or full exception tracebacks.
            job.error_message = f"{type(exc).__name__}: {str(exc)[:500]}"
            meeting = db.get(Meeting, job.meeting_id)
            if meeting is not None:
                meeting.status = MeetingStatus.FAILED
            db.commit()
        raise
    finally:
        db.close()
