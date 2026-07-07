import shutil
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import Settings, get_settings

GENERATED_DIR = Path(__file__).resolve().parents[2] / "data" / "generated" / "videos"
UPLOAD_DIR = Path(__file__).resolve().parents[2] / "data" / "uploads"


def save_upload(upload: UploadFile) -> Path:
    if not upload.content_type or upload.content_type not in {
        "image/jpeg",
        "image/png",
        "image/webp",
    }:
        raise ValueError("Please upload a JPG, PNG, or WEBP image.")

    suffix = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
    }[upload.content_type]

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    destination = UPLOAD_DIR / f"{uuid.uuid4().hex}{suffix}"

    with destination.open("wb") as handle:
        shutil.copyfileobj(upload.file, handle)

    return destination


def generate_video(image_path: Path, prompt: str, user_id: int, settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    from ai.image_to_video import generate_image_to_video

    user_output_dir = GENERATED_DIR / str(user_id)
    result = generate_image_to_video(
        image_path,
        prompt,
        user_output_dir,
        api_token=settings.replicate_api_token,
        model=settings.replicate_image_to_video_model,
        demo_mode=settings.image_to_video_demo,
        duration=settings.image_to_video_duration,
    )
    video_path: Path = result["video_path"]
    return {
        **result,
        "video_url": f"/media/generated/{user_id}/{video_path.name}",
    }


def cleanup_path(path: Path) -> None:
    if path.exists():
        path.unlink(missing_ok=True)
