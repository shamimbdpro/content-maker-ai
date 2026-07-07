from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.domain.models import Subscription, UsageLog, User, UserRole
from app.domain.plans import PLANS, get_plan
from app.domain.roles import is_system_owner
from app.services.subscription_service import (
    activate_plan,
    ensure_subscription,
    get_subscription_summary,
    requires_subscription,
)


def get_admin_overview(db: Session) -> dict:
    total_users = db.query(func.count(User.id)).scalar() or 0
    active_users = db.query(func.count(User.id)).filter(User.is_active.is_(True)).scalar() or 0
    total_usage = db.query(func.coalesce(func.sum(UsageLog.credits), 0)).scalar() or 0

    plan_counts = dict(
        db.query(Subscription.plan_id, func.count(Subscription.id))
        .group_by(Subscription.plan_id)
        .all()
    )
    plans = [
        {
            "plan_id": plan_id,
            "plan_name": plan.name,
            "count": plan_counts.get(plan_id, 0),
        }
        for plan_id, plan in PLANS.items()
    ]

    recent_users = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.subscription))
        .order_by(User.created_at.desc())
        .limit(5)
        .all()
    )

    return {
        "total_users": total_users,
        "active_users": active_users,
        "inactive_users": total_users - active_users,
        "total_credits_used": int(total_usage),
        "plans": plans,
        "recent_users": [_serialize_user(user, db) for user in recent_users],
    }


def list_users(db: Session) -> list[dict]:
    users = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.subscription))
        .order_by(User.created_at.desc())
        .all()
    )
    return [_serialize_user(user, db) for user in users]


def list_subscriptions(db: Session) -> list[dict]:
    subscriptions = (
        db.query(Subscription)
        .options(joinedload(Subscription.user).joinedload(User.role))
        .join(User)
        .filter(User.subscription_required.is_(True))
        .filter(User.id != 1)
        .order_by(Subscription.updated_at.desc())
        .all()
    )
    return [_serialize_subscription(sub, db) for sub in subscriptions]


def list_usage(db: Session, limit: int = 50) -> list[dict]:
    logs = (
        db.query(UsageLog)
        .options(joinedload(UsageLog.user))
        .order_by(UsageLog.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": log.id,
            "user_id": log.user_id,
            "user_email": log.user.email if log.user else None,
            "feature": log.feature,
            "credits": log.credits,
            "detail": log.detail,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]


def list_roles(db: Session) -> list[dict]:
    roles = db.query(UserRole).order_by(UserRole.id).all()
    return [{"id": role.id, "name": role.name, "description": role.description} for role in roles]


def update_user(
    db: Session,
    user: User,
    *,
    full_name: str | None = None,
    is_active: bool | None = None,
    user_role_id: int | None = None,
    subscription_required: bool | None = None,
    acting_admin: User,
) -> dict:
    if user.id == acting_admin.id:
        if is_active is False:
            raise ValueError("You cannot deactivate your own account")
        if user_role_id is not None and user_role_id != acting_admin.user_role_id:
            raise ValueError("You cannot change your own admin role")
        if subscription_required is not None and subscription_required != user.subscription_required:
            raise ValueError("You cannot change your own subscription setting")

    if is_system_owner(user) and subscription_required is True:
        raise ValueError("System owner always has subscription waived")

    if full_name is not None:
        user.full_name = full_name.strip()
    if is_active is not None:
        user.is_active = is_active
    if user_role_id is not None:
        role = db.get(UserRole, user_role_id)
        if not role:
            raise ValueError("Invalid role")
        user.user_role_id = user_role_id
    if subscription_required is not None:
        user.subscription_required = subscription_required

    db.add(user)
    db.commit()
    db.refresh(user)
    return _serialize_user(user, db)


def update_subscription(
    db: Session,
    user: User,
    *,
    plan_id: str | None = None,
    status: str | None = None,
    credits_used: int | None = None,
) -> dict:
    if not requires_subscription(user):
        raise ValueError("This account does not require a subscription")

    sub = ensure_subscription(db, user)

    if plan_id is not None:
        if plan_id not in PLANS:
            raise ValueError("Invalid plan")
        activate_plan(db, user, plan_id)
        db.refresh(user)
        sub = user.subscription

    if status is not None:
        sub.status = status
    if credits_used is not None:
        if credits_used < 0:
            raise ValueError("Credits used cannot be negative")
        sub.credits_used = credits_used

    db.add(sub)
    db.commit()
    db.refresh(user)
    return _serialize_subscription(sub, db)


def _serialize_user(user: User, db: Session) -> dict:
    subscription = get_subscription_summary(db, user)
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "is_active": user.is_active,
        "subscription_required": user.subscription_required,
        "created_at": user.created_at.isoformat(),
        "role": {
            "id": user.role.id,
            "name": user.role.name,
            "description": user.role.description,
        },
        "subscription": subscription,
    }


def _serialize_subscription(sub: Subscription, db: Session) -> dict:
    summary = get_subscription_summary(db, sub.user)
    return {
        "id": sub.id,
        "user_id": sub.user_id,
        "user_email": sub.user.email,
        "user_name": sub.user.full_name,
        "user_role": sub.user.role.name if sub.user.role else None,
        **summary,
        "stripe_subscription_id": sub.stripe_subscription_id,
        "current_period_start": sub.current_period_start.isoformat() if sub.current_period_start else None,
        "updated_at": sub.updated_at.isoformat(),
    }
