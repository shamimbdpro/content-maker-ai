from pathlib import Path
import json

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.security.deps import get_admin_user, get_optional_user
from app.domain.menu import get_app_menu
from app.domain.models import User
from app.domain.plans import PLANS
from app.services import admin_service
from app.services.subscription_service import get_subscription_summary, requires_subscription

router = APIRouter(tags=["pages"])
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parents[1] / "web" / "templates"))
_settings = get_settings()


def _ctx(db: Session, user: User | None, active_page: str = "", **extra):
    return {
        "user": user,
        "plans": PLANS.values(),
        "subscription": get_subscription_summary(db, user) if user else None,
        "menu": get_app_menu(user),
        "active_page": active_page,
        "brand_name": _settings.brand_name,
        "brand_domain": _settings.brand_domain,
        **extra,
    }


@router.get("/", response_class=HTMLResponse)
def landing(request: Request, db: Session = Depends(get_db), user: User | None = Depends(get_optional_user)):
    return templates.TemplateResponse(request, "landing.html", _ctx(db, user))


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request, db: Session = Depends(get_db), user: User | None = Depends(get_optional_user)):
    return templates.TemplateResponse(request, "login.html", _ctx(db, user))


@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request, db: Session = Depends(get_db), user: User | None = Depends(get_optional_user)):
    return templates.TemplateResponse(request, "register.html", _ctx(db, user))


@router.get("/pricing", response_class=HTMLResponse)
def pricing_page(request: Request, db: Session = Depends(get_db), user: User | None = Depends(get_optional_user)):
    if user and not requires_subscription(user):
        return RedirectResponse(url="/dashboard", status_code=302)
    template = "pricing_app.html" if user else "pricing.html"
    return templates.TemplateResponse(request, template, _ctx(db, user, active_page="pricing"))


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard_page(request: Request, db: Session = Depends(get_db), user: User | None = Depends(get_optional_user)):
    return templates.TemplateResponse(request, "dashboard.html", _ctx(db, user, active_page="dashboard"))


@router.get("/tools/transcribe", response_class=HTMLResponse)
def transcribe_tool_page(request: Request, db: Session = Depends(get_db), user: User | None = Depends(get_optional_user)):
    return templates.TemplateResponse(request, "transcribe_tool.html", _ctx(db, user, active_page="transcribe"))


@router.get("/tools/youtube", response_class=HTMLResponse)
def youtube_tool_page(request: Request, db: Session = Depends(get_db), user: User | None = Depends(get_optional_user)):
    return templates.TemplateResponse(request, "youtube_tool.html", _ctx(db, user, active_page="translate"))


@router.get("/tools/image-to-video", response_class=HTMLResponse)
def image_to_video_tool_page(
    request: Request,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    return templates.TemplateResponse(
        request,
        "image_to_video_tool.html",
        _ctx(
            db,
            user,
            active_page="image_to_video",
            image_to_video_credits=_settings.image_to_video_credits,
        ),
    )


@router.get("/admin", response_class=HTMLResponse)
def admin_dashboard_page(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_admin_user),
):
    overview = admin_service.get_admin_overview(db)
    usage = admin_service.list_usage(db, limit=10)
    return templates.TemplateResponse(
        request,
        "admin_dashboard.html",
        _ctx(db, user, active_page="admin", overview=overview, usage_history=usage),
    )


@router.get("/admin/users", response_class=HTMLResponse)
def admin_users_page(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_admin_user),
):
    users = [u for u in admin_service.list_users(db) if u["id"] != user.id]
    roles = admin_service.list_roles(db)
    return templates.TemplateResponse(
        request,
        "admin_users.html",
        _ctx(
            db,
            user,
            active_page="admin_users",
            admin_users=users,
            admin_roles=roles,
            admin_users_json=json.dumps({u["id"]: u for u in users}),
        ),
    )


@router.get("/admin/subscriptions", response_class=HTMLResponse)
def admin_subscriptions_page(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_admin_user),
):
    subscriptions = [s for s in admin_service.list_subscriptions(db) if s["user_id"] != user.id]
    return templates.TemplateResponse(
        request,
        "admin_subscriptions.html",
        _ctx(
            db,
            user,
            active_page="admin_subscriptions",
            plans=PLANS.values(),
            admin_subscriptions=subscriptions,
            admin_subscriptions_json=json.dumps({s["user_id"]: s for s in subscriptions}),
        ),
    )
