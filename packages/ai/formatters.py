"""Format translated output as plain text and SRT subtitles."""

from __future__ import annotations

from ai.captions import CaptionSegment


def _format_timestamp(seconds: float) -> str:
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def to_plain_text(
    segments: list[CaptionSegment],
    include_timestamps: bool = True,
) -> str:
    lines: list[str] = []
    for seg in segments:
        if include_timestamps:
            lines.append(f"[{_format_timestamp(seg.start)}] {seg.text}")
        else:
            lines.append(seg.text)
    return "\n".join(lines)


def to_srt(segments: list[CaptionSegment]) -> str:
    blocks: list[str] = []
    for index, seg in enumerate(segments, start=1):
        start = _format_timestamp(seg.start)
        end = _format_timestamp(seg.end)
        blocks.append(f"{index}\n{start} --> {end}\n{seg.text}\n")
    return "\n".join(blocks)
