"""ElevenLabs Scribe-style transcript format."""

from __future__ import annotations

import json
import math
import re
from dataclasses import asdict, dataclass, field


@dataclass
class WordToken:
    text: str
    start: float
    end: float
    type: str = "word"
    logprob: float | None = None
    speaker_id: str | None = None


@dataclass
class ScribeTranscript:
    text: str
    language_code: str
    words: list[WordToken] = field(default_factory=list)
    language_probability: float | None = None
    audio_duration_secs: float | None = None

    def to_dict(self) -> dict:
        payload = {
            "language_code": self.language_code,
            "text": self.text,
            "words": [
                {
                    k: v
                    for k, v in asdict(word).items()
                    if v is not None
                }
                for word in self.words
            ],
        }
        if self.language_probability is not None:
            payload["language_probability"] = round(self.language_probability, 4)
        if self.audio_duration_secs is not None:
            payload["audio_duration_secs"] = round(self.audio_duration_secs, 3)
        return payload

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)


def _append_spacing(words: list[WordToken], start: float, end: float) -> None:
    if end <= start:
        end = start + 0.01
    words.append(WordToken(text=" ", start=start, end=end, type="spacing"))


def segments_to_words(segments: list) -> list[WordToken]:
    """Estimate word-level timestamps from caption segments."""
    words: list[WordToken] = []

    for segment in segments:
        tokens = re.findall(r"\S+|\s+", segment.text)
        if not tokens:
            continue

        spoken = [token for token in tokens if token.strip()]
        if not spoken:
            continue

        slot = max(segment.duration, 0.05) / len(spoken)
        cursor = segment.start

        for index, token in enumerate(spoken):
            start = cursor
            end = segment.end if index == len(spoken) - 1 else cursor + slot
            words.append(WordToken(text=token, start=start, end=end, type="word"))
            cursor = end
            if index < len(spoken) - 1:
                _append_spacing(words, end, min(end + 0.02, segment.end))

    return words


def whisper_words_to_tokens(raw_words: list) -> list[WordToken]:
    """Convert faster-whisper word objects to Scribe tokens."""
    words: list[WordToken] = []

    for index, item in enumerate(raw_words):
        text = item.word.strip()
        if not text:
            continue

        logprob = None
        if item.probability and item.probability > 0:
            logprob = round(math.log(item.probability), 3)

        words.append(
            WordToken(
                text=text,
                start=item.start,
                end=item.end,
                type="word",
                logprob=logprob,
            )
        )

        if index < len(raw_words) - 1:
            next_start = raw_words[index + 1].start
            gap_end = max(item.end, next_start)
            _append_spacing(words, item.end, gap_end)

    return words


def build_scribe_transcript(
    text: str,
    language_code: str,
    words: list[WordToken],
    language_probability: float | None = None,
    audio_duration_secs: float | None = None,
) -> ScribeTranscript:
    clean_text = " ".join(part.text for part in words if part.type == "word")
    if not clean_text:
        clean_text = text.strip()

    duration = audio_duration_secs
    if duration is None and words:
        duration = max(word.end for word in words)

    return ScribeTranscript(
        text=clean_text,
        language_code=language_code,
        words=words,
        language_probability=language_probability,
        audio_duration_secs=duration,
    )


def segments_to_scribe(
    segments: list,
    language_code: str,
    language_probability: float | None = None,
    audio_duration_secs: float | None = None,
) -> ScribeTranscript:
    words = segments_to_words(segments)
    text = " ".join(segment.text.strip() for segment in segments if segment.text.strip())
    return build_scribe_transcript(
        text=text,
        language_code=language_code,
        words=words,
        language_probability=language_probability,
        audio_duration_secs=audio_duration_secs,
    )
