import json
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    ActionItem,
    Decision,
    JobStatus,
    Meeting,
    MeetingMinutes,
    MeetingStatus,
    ProcessingJob,
    Recording,
    Transcript,
)
from app.schemas import JobRead, MeetingCreate, MeetingRead, TranscriptRead
from app.services.storage import save_upload
from app.worker.tasks.analysis import analyze_meeting
from app.worker.tasks.transcription import transcribe_recording

router = APIRouter(prefix="/meetings", tags=["meetings"])


@router.post("", response_model=MeetingRead, status_code=status.HTTP_201_CREATED)
def create_meeting(payload: MeetingCreate, db: Session = Depends(get_db)):
    if payload.teams_meeting_id and db.scalar(
        select(Meeting).where(Meeting.teams_meeting_id == payload.teams_meeting_id)
    ):
        raise HTTPException(409, "Teams meeting already exists")
    row = Meeting(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("", response_model=list[MeetingRead])
def list_meetings(limit: int = 50, db: Session = Depends(get_db)):
    return list(
        db.scalars(
            select(Meeting)
            .order_by(Meeting.created_at.desc())
            .limit(max(1, min(limit, 200)))
        )
    )


@router.get("/jobs/{job_id}", response_model=JobRead)
def get_job(job_id: str, db: Session = Depends(get_db)):
    row = db.get(ProcessingJob, job_id)
    if not row:
        raise HTTPException(404, "Job not found")
    return row


@router.get("/{meeting_id}", response_model=MeetingRead)
def get_meeting(meeting_id: str, db: Session = Depends(get_db)):
    row = db.get(Meeting, meeting_id)
    if not row:
        raise HTTPException(404, "Meeting not found")
    return row


@router.post("/{meeting_id}/recordings", status_code=status.HTTP_202_ACCEPTED)
async def upload_recording(
    meeting_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    meeting = db.get(Meeting, meeting_id)
    if not meeting:
        raise HTTPException(404, "Meeting not found")
    try:
        path, size, digest = await save_upload(meeting_id, file)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc

    row = Recording(
        meeting_id=meeting_id,
        original_filename=Path(file.filename or "recording").name,
        storage_path=str(path),
        content_type=file.content_type,
        size_bytes=size,
        sha256=digest,
    )
    job = ProcessingJob(meeting_id=meeting_id, job_type="TRANSCRIBE", status=JobStatus.QUEUED)
    meeting.status = MeetingStatus.RECORDING_AVAILABLE
    db.add_all([row, job])
    db.commit()
    db.refresh(row)
    db.refresh(job)
    return {
        "recording_id": row.id,
        "job_id": job.id,
        "status": job.status.value,
        "sha256": digest,
    }


@router.post("/{meeting_id}/transcribe", status_code=status.HTTP_202_ACCEPTED)
def request_transcription(meeting_id: str, db: Session = Depends(get_db)):
    meeting = db.get(Meeting, meeting_id)
    if not meeting:
        raise HTTPException(404, "Meeting not found")
    recording = db.scalar(
        select(Recording)
        .where(Recording.meeting_id == meeting_id)
        .order_by(Recording.created_at.desc())
    )
    if not recording:
        raise HTTPException(409, "Upload a recording first")

    job = ProcessingJob(meeting_id=meeting_id, job_type="TRANSCRIBE", status=JobStatus.QUEUED)
    db.add(job)
    db.commit()
    db.refresh(job)
    try:
        transcribe_recording.delay(job.id, recording.id)
    except Exception as exc:
        job.status = JobStatus.FAILED
        job.error_message = f"QueueUnavailable: {type(exc).__name__}"
        db.commit()
        raise HTTPException(503, "Background worker queue is unavailable") from exc
    return {"job_id": job.id, "status": job.status.value}



@router.post("/{meeting_id}/analyze", status_code=status.HTTP_202_ACCEPTED)
def request_analysis(meeting_id: str, db: Session = Depends(get_db)):
    meeting = db.get(Meeting, meeting_id)
    if not meeting:
        raise HTTPException(404, "Meeting not found")
    transcript = db.scalar(
        select(Transcript)
        .where(Transcript.meeting_id == meeting_id)
        .order_by(Transcript.created_at.desc())
    )
    if transcript is None:
        raise HTTPException(409, "Transcribe a recording before requesting analysis")

    active_job = db.scalar(
        select(ProcessingJob).where(
            ProcessingJob.meeting_id == meeting_id,
            ProcessingJob.job_type == "ANALYZE",
            ProcessingJob.status.in_([JobStatus.QUEUED, JobStatus.RUNNING]),
        )
    )
    if active_job is not None:
        return {"job_id": active_job.id, "status": active_job.status.value}

    job = ProcessingJob(meeting_id=meeting_id, job_type="ANALYZE", status=JobStatus.QUEUED)
    db.add(job)
    db.commit()
    db.refresh(job)
    try:
        analyze_meeting.delay(job.id, transcript.id)
    except Exception as exc:
        job.status = JobStatus.FAILED
        job.error_message = f"QueueUnavailable: {type(exc).__name__}"
        db.commit()
        raise HTTPException(503, "Background worker queue is unavailable") from exc
    return {"job_id": job.id, "status": job.status.value}

@router.get("/{meeting_id}/minutes")
def get_minutes(meeting_id: str, db: Session = Depends(get_db)):
    if not db.get(Meeting, meeting_id):
        raise HTTPException(404, "Meeting not found")
    row = db.scalar(
        select(MeetingMinutes)
        .where(MeetingMinutes.meeting_id == meeting_id)
        .order_by(MeetingMinutes.version.desc())
    )
    if row is None:
        raise HTTPException(404, "Minutes have not been generated")
    return {
        "id": row.id,
        "version": row.version,
        "status": row.status,
        "content": json.loads(row.content_json),
    }


@router.get("/{meeting_id}/decisions")
def get_decisions(meeting_id: str, db: Session = Depends(get_db)):
    if not db.get(Meeting, meeting_id):
        raise HTTPException(404, "Meeting not found")
    rows = db.scalars(
        select(Decision).where(Decision.meeting_id == meeting_id)
    )
    return [
        {
            "id": row.id,
            "description": row.description,
            "source_segment_id": row.source_segment_id,
            "confidence": row.confidence,
        }
        for row in rows
    ]


@router.get("/{meeting_id}/action-items")
def get_action_items(meeting_id: str, db: Session = Depends(get_db)):
    if not db.get(Meeting, meeting_id):
        raise HTTPException(404, "Meeting not found")
    rows = db.scalars(
        select(ActionItem).where(ActionItem.meeting_id == meeting_id)
    )
    return [
        {
            "id": row.id,
            "task": row.task,
            "owner_name": row.owner_name,
            "deadline": row.deadline,
            "status": row.status,
            "source_segment_id": row.source_segment_id,
        }
        for row in rows
    ]


@router.get("/{meeting_id}/transcript", response_model=list[TranscriptRead])
def get_transcripts(meeting_id: str, db: Session = Depends(get_db)):
    if not db.get(Meeting, meeting_id):
        raise HTTPException(404, "Meeting not found")
    return list(db.scalars(select(Transcript).where(Transcript.meeting_id == meeting_id)))
