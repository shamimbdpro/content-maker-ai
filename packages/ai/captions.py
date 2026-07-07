"""Fetch existing YouTube captions when available."""

from __future__ import annotations

import re
from dataclasses import dataclass

from youtube_transcript_api import (
    NoTranscriptFound,
    TranscriptsDisabled,
    YouTubeTranscriptApi,
)


@dataclass
class CaptionSegment:
    start: float
    duration: float
    text: str

    @property
    def end(self) -> float:
        return self.start + self.duration


def extract_video_id(url: str) -> str:
    """Extract YouTube video ID from common URL formats."""
    patterns = [
        r"(?:v=|/v/|youtu\.be/|/embed/|/shorts/)([a-zA-Z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    raise ValueError("Could not parse YouTube video ID from URL.")


def _target_languages(language_hint: str) -> list[str]:
    if language_hint == "bn":
        return ["bn", "bn-BD", "bn-IN"]
    if language_hint == "ml":
        return ["ml"]
    return [language_hint]


def _caption_fallback_languages(language_hint: str) -> list[str]:
    """When exact language captions are missing, try related tracks before Whisper."""
    if language_hint == "bn":
        return ["ml", "hi", "as", "en"]
    if language_hint == "ml":
        return ["bn", "hi", "en"]
    if language_hint == "hi":
        return ["bn", "en"]
    return ["en"]


def _lang_matches(code: str, language_hint: str) -> bool:
    code = (code or "").lower()
    hint = language_hint.lower()
    if hint == "bn":
        return code == "bn" or code.startswith("bn-")
    return code == hint or code.startswith(f"{hint}-")


def fetch_captions(url: str, language_hint: str | None = None) -> tuple[list[CaptionSegment], str] | None:
    """
    Fetch YouTube captions.

    When language_hint is set (e.g. "bn"), prefers that language, then related
    caption tracks, before returning None so Whisper can transcribe instead.
    """
    video_id = extract_video_id(url)
    api = YouTubeTranscriptApi()

    try:
        transcript_list = api.list(video_id)
    except (TranscriptsDisabled, NoTranscriptFound):
        return None

    transcript = None
    source_lang = "auto"

    if language_hint and language_hint != "auto":
        targets = _target_languages(language_hint)
        getters = [
            lambda t=targets: transcript_list.find_manually_created_transcript(t),
            lambda t=targets: transcript_list.find_generated_transcript(t),
        ]
        for getter in getters:
            try:
                candidate = getter()
                if _lang_matches(candidate.language_code, language_hint):
                    transcript = candidate
                    source_lang = transcript.language_code
                    break
            except NoTranscriptFound:
                continue

        if transcript is None:
            fallback_targets = _caption_fallback_languages(language_hint)
            for lang in fallback_targets:
                for finder in (
                    transcript_list.find_manually_created_transcript,
                    transcript_list.find_generated_transcript,
                ):
                    try:
                        transcript = finder([lang])
                        source_lang = transcript.language_code
                        break
                    except NoTranscriptFound:
                        continue
                if transcript is not None:
                    break
    else:
        targets = ["bn", "bn-BD", "bn-IN", "hi", "as", "ur", "en"]
        getters = [
            lambda: transcript_list.find_manually_created_transcript(["bn", "bn-BD", "bn-IN"]),
            lambda: transcript_list.find_generated_transcript(["bn", "bn-BD", "bn-IN"]),
            lambda: transcript_list.find_manually_created_transcript(targets),
            lambda: transcript_list.find_generated_transcript(targets),
        ]
        for getter in getters:
            try:
                candidate = getter()
                transcript = candidate
                source_lang = transcript.language_code
                break
            except NoTranscriptFound:
                continue

    if transcript is None:
        return None

    fetched = transcript.fetch()
    segments = [
        CaptionSegment(
            start=snippet.start,
            duration=snippet.duration,
            text=snippet.text.replace("\n", " ").strip(),
        )
        for snippet in fetched
        if snippet.text.strip()
    ]
    if not segments:
        return None

    return segments, source_lang
