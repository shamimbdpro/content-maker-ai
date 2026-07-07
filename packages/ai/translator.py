"""Translate text segments to Bangla using free Google Translate."""

from __future__ import annotations

import time

from deep_translator import GoogleTranslator

from ai.captions import CaptionSegment

CHUNK_CHAR_LIMIT = 4500


def _translate_text(text: str, source_lang: str) -> str:
    src = source_lang if source_lang and source_lang != "auto" else "auto"
    translator = GoogleTranslator(source=src, target="bn")
    return translator.translate(text)


def translate_segments(
    segments: list[CaptionSegment],
    source_lang: str = "auto",
) -> list[CaptionSegment]:
    """Translate each caption segment to Bangla."""
    translated: list[CaptionSegment] = []

    for segment in segments:
        if not segment.text.strip():
            continue
        try:
            bangla = _translate_text(segment.text, source_lang)
        except Exception:
            # Retry once on rate-limit or transient errors.
            time.sleep(0.5)
            bangla = _translate_text(segment.text, source_lang)

        translated.append(
            CaptionSegment(
                start=segment.start,
                duration=segment.duration,
                text=bangla,
            )
        )
        time.sleep(0.05)

    return translated


def translate_full_text(text: str, source_lang: str = "auto") -> str:
    """Translate a long block of text to Bangla in chunks."""
    if not text.strip():
        return ""

    chunks: list[str] = []
    current = ""
    for line in text.splitlines():
        candidate = f"{current}\n{line}".strip() if current else line
        if len(candidate) > CHUNK_CHAR_LIMIT:
            if current:
                chunks.append(current)
            current = line
        else:
            current = candidate
    if current:
        chunks.append(current)

    translated_parts = [_translate_text(chunk, source_lang) for chunk in chunks]
    return "\n".join(translated_parts)
