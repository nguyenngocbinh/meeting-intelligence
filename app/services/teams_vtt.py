from dataclasses import dataclass
import re


@dataclass
class VttCue:
    start_seconds: float
    end_seconds: float
    speaker: str | None
    text: str


_TIMESTAMP = re.compile(
    r"(?P<start>\d{2}:\d{2}:\d{2}\.\d{3})\s+-->\s+"
    r"(?P<end>\d{2}:\d{2}:\d{2}\.\d{3})"
)


def _seconds(value: str) -> float:
    hours, minutes, seconds = value.split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def parse_vtt(content: str) -> list[VttCue]:
    """Parse standard WebVTT cues and preserve speaker labels when present."""
    lines = content.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    cues: list[VttCue] = []
    i = 0
    while i < len(lines):
        match = _TIMESTAMP.search(lines[i])
        if not match:
            i += 1
            continue
        start, end = _seconds(match.group("start")), _seconds(match.group("end"))
        i += 1
        body: list[str] = []
        while i < len(lines) and lines[i].strip():
            body.append(lines[i].strip())
            i += 1
        raw = " ".join(body)
        # Teams VTT variants commonly encode a speaker as <v Speaker Name>.
        speaker_match = re.match(r"<v(?:\s+([^>]+))?>(.*?)</v>", raw, flags=re.IGNORECASE)
        speaker = speaker_match.group(1).strip() if speaker_match and speaker_match.group(1) else None
        text = speaker_match.group(2).strip() if speaker_match else re.sub(r"<[^>]+>", "", raw).strip()
        if end >= start and text:
            cues.append(VttCue(start, end, speaker, text))
        i += 1
    return cues
