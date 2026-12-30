from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401
from app.database import Base
from app.models import (
    ActionItem,
    Decision,
    JobStatus,
    Meeting,
    MeetingStatus,
    MeetingMinutes,
    ProcessingJob,
    Transcript,
    TranscriptSegment,
)
from app.services.ollama import ActionDraft, DecisionDraft, MeetingAnalysis
from app.worker.tasks import analysis


def test_analysis_worker_persists_traceable_draft_minutes(monkeypatch, tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'analysis.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr(analysis, "SessionLocal", factory)

    with factory() as db:
        meeting = Meeting(subject="Analysis test")
        db.add(meeting)
        db.flush()
        transcript = Transcript(
            meeting_id=meeting.id,
            language="vi",
            engine="tinyasr",
            text="Chốt lịch rà soát PD. Gửi báo cáo.",
        )
        db.add(transcript)
        db.flush()
        segment = TranscriptSegment(
            transcript_id=transcript.id,
            start_seconds=0.2,
            end_seconds=1.4,
            text="Chốt lịch rà soát PD.",
        )
        db.add(segment)
        db.flush()
        job = ProcessingJob(meeting_id=meeting.id, job_type="ANALYZE")
        db.add(job)
        db.commit()
        job_id, transcript_id, meeting_id, segment_id = (
            job.id,
            transcript.id,
            meeting.id,
            segment.id,
        )

    result = MeetingAnalysis(
        model_name="qwen3.5:4b",
        summary="Cuộc họp chốt lịch rà soát PD.",
        topics=["PD"],
        decisions=[
            DecisionDraft(
                description="Chốt lịch rà soát PD.",
                source_segment_ids=[segment_id],
            )
        ],
        action_items=[
            ActionDraft(
                task="Gửi báo cáo.",
                owner_name="Nguyen Van A",
                source_segment_ids=[segment_id],
            )
        ],
        risks=[],
        open_questions=[],
    )
    monkeypatch.setattr(analysis, "analyze_segments", lambda segments: result)

    response = analysis.analyze_meeting.run(job_id, transcript_id)
    assert response["status"] == JobStatus.SUCCEEDED.value

    with factory() as db:
        job = db.get(ProcessingJob, job_id)
        meeting = db.get(Meeting, meeting_id)
        minutes = db.scalar(
            select(MeetingMinutes).where(MeetingMinutes.meeting_id == meeting_id)
        )
        decisions = list(
            db.scalars(select(Decision).where(Decision.meeting_id == meeting_id))
        )
        actions = list(
            db.scalars(select(ActionItem).where(ActionItem.meeting_id == meeting_id))
        )
        assert job.status == JobStatus.SUCCEEDED
        assert meeting.status == MeetingStatus.MINUTES_GENERATED
        assert minutes.status == "DRAFT"
        assert len(decisions) == 1
        assert decisions[0].source_segment_id == segment_id
        assert len(actions) == 1
        assert actions[0].source_segment_id == segment_id

    engine.dispose()
