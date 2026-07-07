"""Transcribe audio with faster-whisper (free, runs locally)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from faster_whisper import WhisperModel

from ai.captions import CaptionSegment
from ai.scribe_format import ScribeTranscript, whisper_words_to_tokens

BENGALI_PROMPT = "বাংলা ভাষায় কথা বলা হচ্ছে।"


@dataclass
class TranscriptionResult:
    segments: list[CaptionSegment]
    detected_language: str
    language_probability: float | None = None
    audio_duration_secs: float | None = None
    scribe: ScribeTranscript | None = None


INDIC_LANGUAGE_CODES = {"bn", "hi", "ur", "as", "ml", "ta", "te", "kn", "mr", "gu", "pa"}


def pick_whisper_model(language: str | None, model_size: str) -> str:
    """Whisper base is too weak for Indic languages — upgrade automatically."""
    if model_size != "base":
        return model_size
    if language in INDIC_LANGUAGE_CODES or language in {None, "auto"}:
        return "small"
    return model_size


def transcribe_audio(
    audio_path: Path,
    model_size: str = "base",
    language: str | None = None,
) -> TranscriptionResult:
    """Transcribe audio file and return Scribe-style word timestamps."""
    model_size = pick_whisper_model(language, model_size)
    model = WhisperModel(model_size, device="cpu", compute_type="int8")

    transcribe_kwargs: dict = {
        "beam_size": 5,
        "vad_filter": True,
        "word_timestamps": True,
        "condition_on_previous_text": False,
        "temperature": 0.0,
    }

    if language and language != "auto":
        transcribe_kwargs["language"] = language
        if language == "bn":
            transcribe_kwargs["initial_prompt"] = BENGALI_PROMPT

    segments_iter, info = model.transcribe(str(audio_path), **transcribe_kwargs)

    segments: list[CaptionSegment] = []
    raw_words = []

    for seg in segments_iter:
        if not seg.text.strip():
            continue

        segments.append(
            CaptionSegment(
                start=seg.start,
                duration=max(seg.end - seg.start, 0.01),
                text=seg.text.strip(),
            )
        )

        if seg.words:
            raw_words.extend(seg.words)

    detected = info.language or language or "unknown"

    # Retry with forced Bengali if auto-detect picked something else but user wanted Bangla.
    if language == "bn" and detected != "bn" and not segments:
        segments_iter, info = model.transcribe(
            str(audio_path),
            beam_size=5,
            vad_filter=True,
            word_timestamps=True,
            language="bn",
            initial_prompt=BENGALI_PROMPT,
            condition_on_previous_text=False,
            temperature=0.0,
        )
        segments = []
        raw_words = []
        for seg in segments_iter:
            if not seg.text.strip():
                continue
            segments.append(
                CaptionSegment(
                    start=seg.start,
                    duration=max(seg.end - seg.start, 0.01),
                    text=seg.text.strip(),
                )
            )
            if seg.words:
                raw_words.extend(seg.words)
        detected = "bn"

    words = whisper_words_to_tokens(raw_words)
    full_text = " ".join(segment.text for segment in segments)

    scribe = ScribeTranscript(
        text=full_text,
        language_code=detected,
        words=words,
        language_probability=info.language_probability,
        audio_duration_secs=info.duration,
    )

    return TranscriptionResult(
        segments=segments,
        detected_language=detected,
        language_probability=info.language_probability,
        audio_duration_secs=info.duration,
        scribe=scribe,
    )
