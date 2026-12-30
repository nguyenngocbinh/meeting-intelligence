import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401
from app.config import Settings
from app.database import Base
from app.models import (
    JobStatus,
    Meeting,
    MeetingStatus,
    ProcessingJob,
    Recording,
    Transcript,
    TranscriptSegment,
)
from app.services.asr import Segment
from app.worker.tasks import transcription


def _database(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'worker.db'}")
    Base.metadata.create_all(engine)
    return engine, sessionmaker(bind=engine, expire_on_commit=False)


def test_worker_persists_ffmpeg_failure(monkeypatch, tmp_path):
    engine, factory = _database(tmp_path)
    monkeypatch.setattr(transcription, "SessionLocal", factory)
    monkeypatch.setattr(
        transcription,
        "get_settings",
        lambda: Settings(storage_root=tmp_path / "storage"),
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


def test_worker_persists_transcript_and_segments(monkeypatch, tmp_path):
    engine, factory = _database(tmp_path)
    monkeypatch.setattr(transcription, "SessionLocal", factory)
    monkeypatch.setattr(
        transcription,
        "get_settings",
        lambda: Settings(storage_root=tmp_path / "storage"),
    )
    source = tmp_path / "source.wav"
    source.write_bytes(b"fake input")

    def normalize(_source, destination):
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(b"normalized")
        return destination

    class FakeEngine:
        closed = False

        def transcribe(self, audio_path, language):
            assert audio_path.is_file()
            assert language == "vi"
            return [Segment(start=0.2, end=1.4, text="Xin chào cuộc họp.")]

        def close(self):
            self.closed = True

    fake_engine = FakeEngine()
    monkeypatch.setattr(transcription, "normalize_audio", normalize)
    monkeypatch.setattr(transcription, "get_asr_engine", lambda: fake_engine)

    with factory() as db:
        meeting = Meeting(subject="Worker success")
        db.add(meeting)
        db.flush()
        recording = Recording(
            meeting_id=meeting.id,
            original_filename="source.wav",
            storage_path=str(source),
            content_type="audio/wav",
            size_bytes=10,
            sha256="1" * 64,
        )
        job = ProcessingJob(meeting_id=meeting.id, job_type="TRANSCRIBE")
        db.add_all([recording, job])
        db.commit()
        job_id, recording_id, meeting_id = job.id, recording.id, meeting.id

    result = transcription.transcribe_recording.run(job_id, recording_id)
    assert result["status"] == JobStatus.SUCCEEDED.value
    assert fake_engine.closed

    with factory() as db:
        job = db.get(ProcessingJob, job_id)
        meeting = db.get(Meeting, meeting_id)
        transcript = db.scalar(select(Transcript).where(Transcript.meeting_id == meeting_id))
        segments = list(
            db.scalars(
                select(TranscriptSegment).where(
                    TranscriptSegment.transcript_id == transcript.id
                )
            )
        )
        assert job.status == JobStatus.SUCCEEDED
        assert meeting.status == MeetingStatus.TRANSCRIPT_READY
        assert transcript.text == "Xin chào cuộc họp."
        assert len(segments) == 1
        assert segments[0].start_seconds == 0.2
        assert segments[0].end_seconds == 1.4

    engine.dispose()
