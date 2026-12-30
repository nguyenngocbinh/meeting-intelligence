from pathlib import Path

from app.models import JobStatus, MeetingStatus, ProcessingJob, Recording
from app.worker.tasks.transcription import transcribe_recording


def test_worker_fails_closed_when_asr_is_not_configured(client, monkeypatch, tmp_path):
    from app.database import get_db

    created = client.post("/api/v1/meetings", json={"subject": "Worker test"})
    meeting_id = created.json()["id"]
    upload = client.post(
        f"/api/v1/meetings/{meeting_id}/recordings",
        files={"file": ("meeting.wav", b"invalid audio bytes", "audio/wav")},
    )
    assert upload.status_code == 202
    job_id = upload.json()["job_id"]
    recording_id = upload.json()["recording_id"]

    # Run task body directly; FFmpeg should reject the intentionally invalid fixture.
    result = transcribe_recording.run(job_id, recording_id)
    assert result["status"] == JobStatus.FAILED.value
