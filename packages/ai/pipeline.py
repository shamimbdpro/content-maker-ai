"""End-to-end YouTube → Bangla translation pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ai.captions import fetch_captions
from ai.downloader import download_audio
from ai.formatters import to_srt
from ai.scribe_format import ScribeTranscript, segments_to_scribe
from ai.transcriber import pick_whisper_model, transcribe_audio
from ai.translator import translate_segments


@dataclass
class TranscriptionResult:
    title: str
    source_method: str
    source_language: str
    scribe: ScribeTranscript


def transcribe_youtube(
    url: str,
    whisper_model: str = "base",
    work_dir: Path | None = None,
    language_hint: str | None = "bn",
) -> TranscriptionResult:
    """Transcribe a YouTube video in ElevenLabs Scribe format."""
    caption_data = fetch_captions(url, language_hint=language_hint)
    title = "YouTube Video"

    if caption_data:
        original_segments, source_lang = caption_data
        source_method = f"youtube_captions ({source_lang})"
        duration = max((segment.end for segment in original_segments), default=0.0)
        scribe = segments_to_scribe(
            original_segments,
            language_code=source_lang,
            language_probability=1.0,
            audio_duration_secs=duration or None,
        )
    else:
        audio_path, title = download_audio(url, work_dir)
        whisper_lang = None if language_hint in {None, "auto"} else language_hint
        effective_model = pick_whisper_model(whisper_lang, whisper_model)
        transcription = transcribe_audio(
            audio_path,
            model_size=effective_model,
            language=whisper_lang,
        )
        source_lang = transcription.detected_language
        source_method = f"whisper ({effective_model}, lang={whisper_lang or 'auto'})"
        scribe = transcription.scribe or segments_to_scribe(
            transcription.segments,
            language_code=source_lang,
            language_probability=transcription.language_probability,
            audio_duration_secs=transcription.audio_duration_secs,
        )

    return TranscriptionResult(
        title=title,
        source_method=source_method,
        source_language=source_lang,
        scribe=scribe,
    )


@dataclass
class TranslationResult:
    title: str
    source_method: str
    source_language: str
    original_scribe: ScribeTranscript
    bangla_scribe: ScribeTranscript
    srt_text: str


def translate_youtube_to_bangla(
    url: str,
    whisper_model: str = "base",
    work_dir: Path | None = None,
) -> TranslationResult:
    """
    Translate a YouTube video to Bangla.

    1. Use existing YouTube captions when available (fast).
    2. Otherwise download audio and transcribe with Whisper (free, local).
    3. Translate segments to Bangla via Google Translate (free).
    """
    caption_data = fetch_captions(url, language_hint="bn")
    title = "YouTube Video"
    original_scribe: ScribeTranscript

    if caption_data:
        original_segments, source_lang = caption_data
        source_method = "youtube_captions"
        duration = max((segment.end for segment in original_segments), default=0.0)
        original_scribe = segments_to_scribe(
            original_segments,
            language_code=source_lang,
            language_probability=1.0,
            audio_duration_secs=duration or None,
        )
    else:
        audio_path, title = download_audio(url, work_dir)
        transcription = transcribe_audio(audio_path, model_size=whisper_model)
        source_lang = transcription.detected_language
        source_method = f"whisper ({whisper_model})"
        original_scribe = transcription.scribe or segments_to_scribe(
            transcription.segments,
            language_code=source_lang,
            language_probability=transcription.language_probability,
            audio_duration_secs=transcription.audio_duration_secs,
        )
        original_segments = transcription.segments

    bangla_segments = translate_segments(original_segments, source_lang)
    bangla_scribe = segments_to_scribe(
        bangla_segments,
        language_code="bn",
        language_probability=1.0,
        audio_duration_secs=original_scribe.audio_duration_secs,
    )

    return TranslationResult(
        title=title,
        source_method=source_method,
        source_language=source_lang,
        original_scribe=original_scribe,
        bangla_scribe=bangla_scribe,
        srt_text=to_srt(bangla_segments),
    )
