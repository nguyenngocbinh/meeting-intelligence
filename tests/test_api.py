def test_health(client):
    assert client.get("/health/live").json() == {"status": "alive"}


def test_meeting_create_and_read(client):
    response = client.post("/api/v1/meetings", json={"subject": "PD model review"})
    assert response.status_code == 201
    meeting_id = response.json()["id"]
    assert (
        client.get(f"/api/v1/meetings/{meeting_id}").json()["subject"]
        == "PD model review"
    )


def test_missing_meeting(client):
    assert client.get("/api/v1/meetings/not-found").status_code == 404


def test_upload_recording_creates_job(client):
    created = client.post("/api/v1/meetings", json={"subject": "Upload test"})
    meeting_id = created.json()["id"]
    response = client.post(
        f"/api/v1/meetings/{meeting_id}/recordings",
        files={"file": ("meeting.wav", b"RIFF-test-data", "audio/wav")},
    )
    assert response.status_code == 202
    assert response.json()["status"] == "QUEUED"
    assert response.json()["sha256"]
    job_id = response.json()["job_id"]
    assert client.get(f"/api/v1/meetings/jobs/{job_id}").status_code == 200


def test_upload_rejects_unknown_extension(client):
    created = client.post("/api/v1/meetings", json={"subject": "Upload test"})
    response = client.post(
        f"/api/v1/meetings/{created.json()['id']}/recordings",
        files={"file": ("payload.exe", b"not-audio", "application/octet-stream")},
    )
    assert response.status_code == 400


def test_transcribe_endpoint_dispatches_celery_job(client, monkeypatch):
    from app.routers import meetings as meeting_routes

    dispatched = {}
    monkeypatch.setattr(
        meeting_routes.transcribe_recording,
        "delay",
        lambda job_id, recording_id: dispatched.update(
            job_id=job_id, recording_id=recording_id
        ),
    )
    created = client.post("/api/v1/meetings", json={"subject": "Dispatch test"})
    meeting_id = created.json()["id"]
    uploaded = client.post(
        f"/api/v1/meetings/{meeting_id}/recordings",
        files={"file": ("meeting.wav", b"audio", "audio/wav")},
    )
    response = client.post(f"/api/v1/meetings/{meeting_id}/transcribe")
    assert response.status_code == 202
    assert dispatched["recording_id"] == uploaded.json()["recording_id"]
    assert dispatched["job_id"] == response.json()["job_id"]
