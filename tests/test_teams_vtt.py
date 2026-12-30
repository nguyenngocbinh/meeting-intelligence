from app.services.teams_vtt import parse_vtt


def test_parse_vtt_speaker_cue():
    content = """WEBVTT

00:00:01.000 --> 00:00:03.500
<v Nguyen Van A>Xin chào mọi người.</v>

00:00:04.000 --> 00:00:05.000
Không gắn người nói.
"""
    cues = parse_vtt(content)
    assert len(cues) == 2
    assert cues[0].speaker == "Nguyen Van A"
    assert cues[0].text == "Xin chào mọi người."
    assert cues[0].start_seconds == 1
    assert cues[0].end_seconds == 3.5
    assert cues[1].speaker is None
