import httpx
import json as jsonlib
import pytest

from app.config import Settings
from app.services import ollama


def test_ollama_analysis_discards_invalid_source_ids(monkeypatch):
    monkeypatch.setattr(
        ollama,
        "get_settings",
        lambda: Settings(ollama_base_url="http://ollama.local", ollama_model="qwen3.5:4b"),
    )
    payload = {
        "summary": "Đã thống nhất kế hoạch.",
        "topics": ["PD", "PD"],
        "decisions": [
            {
                "description": "Chốt lịch rà soát PD.",
                "source_segment_ids": ["seg-1"],
            },
            {
                "description": "Quyết định không có bằng chứng.",
                "source_segment_ids": ["invented-id"],
            },
        ],
        "action_items": [
            {
                "task": "Gửi báo cáo.",
                "owner_name": None,
                "deadline": None,
                "source_segment_ids": ["seg-1"],
            }
        ],
        "risks": [],
        "open_questions": [],
    }

    def fake_post(url, json, timeout):
        assert url == "http://ollama.local/api/chat"
        assert json["model"] == "qwen3.5:4b"
        return httpx.Response(
            200,
            json={"message": {"content": jsonlib.dumps(payload, ensure_ascii=False)}},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(ollama.httpx, "post", fake_post)
    result = ollama.analyze_segments(
        [{"id": "seg-1", "start_seconds": 0, "end_seconds": 1, "text": "Chốt lịch rà soát PD."}]
    )
    assert result.topics == ["PD"]
    assert len(result.decisions) == 1
    assert result.decisions[0].source_segment_ids == ["seg-1"]
    assert len(result.action_items) == 1


def test_ollama_requires_transcript_segments():
    with pytest.raises(ValueError, match="no segments"):
        ollama.analyze_segments([])
