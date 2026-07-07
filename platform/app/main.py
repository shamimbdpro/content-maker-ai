from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.services.image_to_video_service import GENERATED_DIR
from app.core.database import init_db
from app.api import admin, ai, auth, billing, pages, webhooks


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


settings = get_settings()
app = FastAPI(title=settings.app_name, lifespan=lifespan)

static_dir = Path(__file__).resolve().parent / "web" / "static"
static_dir.mkdir(exist_ok=True)
GENERATED_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
app.mount("/media/generated", StaticFiles(directory=str(GENERATED_DIR)), name="generated-media")

app.include_router(pages.router)
app.include_router(admin.router)
app.include_router(auth.router)
app.include_router(billing.router)
app.include_router(webhooks.router)
app.include_router(ai.router)
