import json
from datetime import datetime

from sqlalchemy import func, select

from app.database import SessionLocal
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
from app.services.ollama import analyze_segments
from app.worker.celery_app import celery_app


@celery_app.task(bind=True, name="meeting.analyze")
def analyze_meeting(self, job_id: str, transcript_id: str) -> dict:
    db = SessionLocal()
    try:
        job = db.get(ProcessingJob, job_id)
        transcript = db.get(Transcript, transcript_id)
        if job is None or transcript is None:
            raise ValueError("Analysis job or transcript was not found")
        if job.status == JobStatus.SUCCEEDED:
            return {"job_id": job_id, "status": job.status.value}
        if job.meeting_id != transcript.meeting_id:
            raise ValueError("Analysis job and transcript do not match")

        meeting = db.get(Meeting, transcript.meeting_id)
        if meeting is None:
            raise ValueError("Meeting was not found")

        job.status = JobStatus.RUNNING
        job.error_message = None
        meeting.status = MeetingStatus.AI_ANALYZING
        db.commit()

        rows = list(
            db.scalars(
                select(TranscriptSegment)
                .where(TranscriptSegment.transcript_id == transcript_id)
                .order_by(TranscriptSegment.start_seconds)
            )
        )
        segments = [
            {
                "id": row.id,
                "start_seconds": row.start_seconds,
                "end_seconds": row.end_seconds,
                "speaker_id": row.speaker_id,
                "text": row.text,
            }
            for row in rows
        ]
        result = analyze_segments(segments)
        allowed_ids = {row.id for row in rows}

        for item in result.decisions:
            source_id = next(
                (value for value in item.source_segment_ids if value in allowed_ids),
                None,
            )
            if source_id:
                db.add(
                    Decision(
                        meeting_id=meeting.id,
                        description=item.description,
                        source_segment_id=source_id,
                    )
                )

        for item in result.action_items:
            source_id = next(
                (value for value in item.source_segment_ids if value in allowed_ids),
                None,
            )
            if not source_id:
                continue
            deadline = None
            if item.deadline:
                try:
                    deadline = datetime.fromisoformat(item.deadline.replace("Z", "+00:00"))
                except ValueError:
                    deadline = None
            db.add(
                ActionItem(
                    meeting_id=meeting.id,
                    task=item.task,
                    owner_name=item.owner_name,
                    deadline=deadline,
                    source_segment_id=source_id,
                )
            )

        content = result.model_dump(mode="json")
        latest_version = db.scalar(
            select(func.max(MeetingMinutes.version)).where(
                MeetingMinutes.meeting_id == meeting.id
            )
        ) or 0
        db.add(
            MeetingMinutes(
                meeting_id=meeting.id,
                version=latest_version + 1,
                status="DRAFT",
                content_json=json.dumps(content, ensure_ascii=False),
            )
        )
        job.status = JobStatus.SUCCEEDED
        meeting.status = MeetingStatus.MINUTES_GENERATED
        db.commit()
        return {"job_id": job_id, "status": JobStatus.SUCCEEDED.value}
    except Exception as exc:
        db.rollback()
        job = db.get(ProcessingJob, job_id)
        if job is not None:
            job.status = JobStatus.FAILED
            job.error_message = f"{type(exc).__name__}: {str(exc)[:500]}"
            meeting = db.get(Meeting, job.meeting_id)
            if meeting is not None:
                meeting.status = MeetingStatus.FAILED
            db.commit()
        raise
    finally:
        db.close()
