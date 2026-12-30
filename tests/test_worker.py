import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401
from app.config import Settings
from app.database import Base
from app.models import JobStatus, Meeting, MeetingStatus, ProcessingJob, Recording
from app.worker.tasks import transcription


def test_worker_persists_ffmpeg_failure(monkeypatch, tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'worker.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr(transcription, "SessionLocal", factory)
    monkeypatch.setattr(
        "app.worker.tasks.transcription.get_settings",
        lambda: Settings(storage_root=tmp_path / "storage"),
        raising=False,
    )

    with factory() as db:
        meeting = Meeting(subject="Worker test")
        db.add(meeting)
        db.flush()
        recording = Recording(
            meeting_id=meeting.id,
            original_filename="broken.wav",
            storage_path=str(tmp_path / "broken.wav"),
            content_type="audio/wav",
            size_bytes=10,
            sha256="0" * 64,
        )
        job = ProcessingJob(meeting_id=meeting.id, job_type="TRANSCRIBE")
        db.add_all([recording, job])
        db.commit()
        job_id, recording_id, meeting_id = job.id, recording.id, meeting.id

    with pytest.raises(FileNotFoundError, match="Recording file is missing"):
        transcription.transcribe_recording.run(job_id, recording_id)

    with factory() as db:
        job = db.get(ProcessingJob, job_id)
        meeting = db.get(Meeting, meeting_id)
        assert job.status == JobStatus.FAILED
        assert "FileNotFoundError" in job.error_message
        assert meeting.status == MeetingStatus.FAILED

    engine.dispose()
