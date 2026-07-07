"""Download audio from YouTube using yt-dlp."""

from __future__ import annotations

import tempfile
from pathlib import Path

import yt_dlp


def download_audio(url: str, output_dir: Path | None = None) -> tuple[Path, str]:
    """Download audio-only from a YouTube URL and return the file path."""
    work_dir = output_dir or Path(tempfile.mkdtemp(prefix="yt-bn-"))
    work_dir.mkdir(parents=True, exist_ok=True)
    output_template = str(work_dir / "audio.%(ext)s")

    opts = {
        "format": "bestaudio/best",
        "outtmpl": output_template,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "128",
            }
        ],
        "quiet": True,
        "no_warnings": True,
    }

    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        title = info.get("title", "video")

    audio_path = work_dir / "audio.mp3"
    if not audio_path.exists():
        candidates = list(work_dir.glob("audio.*"))
        if not candidates:
            raise FileNotFoundError("Audio download failed.")
        audio_path = candidates[0]

    return audio_path, title
