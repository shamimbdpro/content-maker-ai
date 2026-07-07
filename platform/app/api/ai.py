from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ai.image_to_video import ImageToVideoError
from ai.pipeline import transcribe_youtube, translate_youtube_to_bangla
from app.core.config import get_settings
from app.core.database import get_db
from app.security.deps import get_current_user
from app.domain.models import UsageLog, User
from app.domain.schemas import TranscribeRequest, YouTubeTranslateRequest
from app.services.image_to_video_service import cleanup_path, generate_video, save_upload
from app.services.subscription_service import UsageLimitError, consume_credit, get_subscription_summary

settings = get_settings()

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.get("/usage")
def usage_history(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    logs = (
        db.query(UsageLog)
        .filter(UsageLog.user_id == user.id)
        .order_by(UsageLog.created_at.desc())
        .limit(20)
        .all()
    )
    return {
        "subscription": get_subscription_summary(db, user),
        "history": [
            {
                "feature": log.feature,
                "credits": log.credits,
                "detail": log.detail,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ],
    }


@router.post("/transcribe")
def transcribe(
    payload: TranscribeRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Transcribe YouTube audio in ElevenLabs Scribe JSON format."""
    url = payload.url.strip()
    if "youtube.com" not in url and "youtu.be" not in url:
        raise HTTPException(status_code=400, detail="Please provide a valid YouTube URL")

    try:
        consume_credit(db, user, feature="transcribe", credits=1, detail=url)
    except UsageLimitError as exc:
        raise HTTPException(status_code=402, detail=str(exc)) from exc

    try:
        result = transcribe_youtube(url, language_hint=payload.language)
        return {
            "title": result.title,
            "source_language": result.source_language,
            "source_method": result.source_method,
            "transcript": result.scribe.to_dict(),
            "subscription": get_subscription_summary(db, user),
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Transcription failed: {exc}") from exc


@router.post("/youtube-translate")
def youtube_translate(
    payload: YouTubeTranslateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    url = payload.url.strip()
    if "youtube.com" not in url and "youtu.be" not in url:
        raise HTTPException(status_code=400, detail="Please provide a valid YouTube URL")

    try:
        consume_credit(db, user, feature="youtube_translate", credits=1, detail=url)
    except UsageLimitError as exc:
        raise HTTPException(status_code=402, detail=str(exc)) from exc

    try:
        result = translate_youtube_to_bangla(url)
        return {
            "title": result.title,
            "source_language": result.source_language,
            "source_method": result.source_method,
            "bangla": result.bangla_scribe.to_dict(),
            "original": result.original_scribe.to_dict(),
            "subscription": get_subscription_summary(db, user),
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Translation failed: {exc}") from exc


@router.post("/image-to-video")
async def image_to_video(
    image: UploadFile = File(...),
    prompt: str = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Generate a short video from an uploaded image and prompt."""
    prompt = prompt.strip()
    if len(prompt) < 5:
        raise HTTPException(status_code=400, detail="Prompt must be at least 5 characters.")

    credits = settings.image_to_video_credits
    upload_path = None
    try:
        upload_path = save_upload(image)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        consume_credit(db, user, feature="image_to_video", credits=credits, detail=prompt[:120])
    except UsageLimitError as exc:
        cleanup_path(upload_path)
        raise HTTPException(status_code=402, detail=str(exc)) from exc

    try:
        result = generate_video(upload_path, prompt, user.id, settings)
        return {
            "prompt": result["prompt"],
            "method": result["method"],
            "duration_secs": result["duration_secs"],
            "video_url": result["video_url"],
            "subscription": get_subscription_summary(db, user),
        }
    except ImageToVideoError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Video generation failed: {exc}") from exc
    finally:
        cleanup_path(upload_path)
