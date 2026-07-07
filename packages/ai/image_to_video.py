"""Generate short videos from an image and text prompt."""

from __future__ import annotations

import shutil
import subprocess
import uuid
from pathlib import Path

import httpx
from PIL import Image

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_IMAGE_BYTES = 10 * 1024 * 1024


class ImageToVideoError(Exception):
    pass


def validate_image_file(image_path: Path) -> None:
    if not image_path.exists():
        raise ImageToVideoError("Image file not found.")

    size = image_path.stat().st_size
    if size > MAX_IMAGE_BYTES:
        raise ImageToVideoError("Image must be 10 MB or smaller.")

    try:
        with Image.open(image_path) as img:
            img.verify()
    except Exception as exc:
        raise ImageToVideoError("Invalid image file.") from exc


def _download_video(url: str, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=120.0, follow_redirects=True) as client:
        response = client.get(url)
        response.raise_for_status()
        output_path.write_bytes(response.content)


def _generate_with_replicate(
    image_path: Path,
    prompt: str,
    output_path: Path,
    *,
    api_token: str,
    model: str,
    duration: int,
) -> str:
    import replicate

    client = replicate.Client(api_token=api_token)
    with image_path.open("rb") as image_file:
        output = client.run(
            model,
            input={
                "prompt": prompt,
                "start_image": image_file,
                "duration": duration,
            },
        )

    video_url = output
    if isinstance(output, list):
        video_url = output[0]
    if not isinstance(video_url, str) or not video_url.startswith("http"):
        raise ImageToVideoError("Video provider returned an unexpected response.")

    _download_video(video_url, output_path)
    return model


def _generate_demo_video(
    image_path: Path,
    prompt: str,
    output_path: Path,
    *,
    duration: int,
) -> str:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise ImageToVideoError(
            "Set REPLICATE_API_TOKEN for AI video generation, or install ffmpeg for demo mode."
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    frames = max(duration * 25, 1)
    filter_expr = (
        f"scale=1280:720:force_original_aspect_ratio=decrease,"
        f"pad=1280:720:(ow-iw)/2:(oh-ih)/2,"
        f"zoompan=z='min(zoom+0.0015,1.35)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={frames}:s=1280x720:fps=25"
    )

    command = [
        ffmpeg,
        "-y",
        "-loop",
        "1",
        "-i",
        str(image_path),
        "-vf",
        filter_expr,
        "-t",
        str(duration),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output_path),
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise ImageToVideoError(result.stderr.strip() or "ffmpeg failed to create demo video.")

    return "demo (ffmpeg ken burns)"


def generate_image_to_video(
    image_path: Path,
    prompt: str,
    output_dir: Path,
    *,
    api_token: str = "",
    model: str = "kwaivgi/kling-v1.6-standard",
    demo_mode: bool = True,
    duration: int = 5,
) -> dict:
    prompt = prompt.strip()
    if len(prompt) < 5:
        raise ImageToVideoError("Prompt must be at least 5 characters.")

    validate_image_file(image_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{uuid.uuid4().hex}.mp4"

    if api_token:
        method = _generate_with_replicate(
            image_path,
            prompt,
            output_path,
            api_token=api_token,
            model=model,
            duration=duration,
        )
    elif demo_mode:
        method = _generate_demo_video(image_path, prompt, output_path, duration=duration)
    else:
        raise ImageToVideoError(
            "Image-to-video is not configured. Add REPLICATE_API_TOKEN to your .env file."
        )

    return {
        "method": method,
        "video_path": output_path,
        "prompt": prompt,
        "duration_secs": duration,
    }
