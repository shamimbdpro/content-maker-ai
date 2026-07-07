from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.security.deps import get_admin_user
from app.domain.models import User
from app.domain.schemas import AdminSubscriptionUpdate, AdminUserUpdate
from app.services import admin_service

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/overview")
def admin_overview(db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    return admin_service.get_admin_overview(db)


@router.get("/users")
def admin_users(db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    return {"users": admin_service.list_users(db)}


@router.get("/roles")
def admin_roles(db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    return {"roles": admin_service.list_roles(db)}


@router.patch("/users/{user_id}")
def admin_update_user(
    user_id: int,
    payload: AdminUserUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.subscription))
        .filter(User.id == user_id)
        .first()
    )
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    try:
        updated = admin_service.update_user(
            db,
            user,
            full_name=payload.full_name,
            is_active=payload.is_active,
            user_role_id=payload.user_role_id,
            subscription_required=payload.subscription_required,
            acting_admin=admin,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {"user": updated}


@router.get("/subscriptions")
def admin_subscriptions(db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    return {"subscriptions": admin_service.list_subscriptions(db)}


@router.patch("/subscriptions/{user_id}")
def admin_update_subscription(
    user_id: int,
    payload: AdminSubscriptionUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    user = (
        db.query(User)
        .options(joinedload(User.subscription), joinedload(User.role))
        .filter(User.id == user_id)
        .first()
    )
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    try:
        updated = admin_service.update_subscription(
            db,
            user,
            plan_id=payload.plan_id,
            status=payload.status,
            credits_used=payload.credits_used,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {"subscription": updated}


@router.get("/usage")
def admin_usage(db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    return {"history": admin_service.list_usage(db)}
