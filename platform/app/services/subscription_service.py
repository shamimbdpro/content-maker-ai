from datetime import datetime

from sqlalchemy.orm import Session

from app.domain.models import Subscription, UsageLog, User
from app.domain.plans import PLANS, get_plan
from app.domain.roles import is_system_owner


class UsageLimitError(Exception):
    pass


def requires_subscription(user: User) -> bool:
    if is_system_owner(user):
        return False
    return bool(user.subscription_required)


SYSTEM_OWNER_SUBSCRIPTION = {
    "plan_id": "owner",
    "plan_name": "System owner",
    "status": "active",
    "monthly_credits": 0,
    "credits_used": 0,
    "credits_remaining": 0,
    "current_period_end": None,
    "cancel_at_period_end": False,
    "is_unlimited": True,
}

EXEMPT_SUBSCRIPTION = {
    "plan_id": "exempt",
    "plan_name": "Unlimited",
    "status": "active",
    "monthly_credits": 0,
    "credits_used": 0,
    "credits_remaining": 0,
    "current_period_end": None,
    "cancel_at_period_end": False,
    "is_unlimited": True,
}


def ensure_subscription(db: Session, user: User) -> Subscription | None:
    if not requires_subscription(user):
        return None
    if user.subscription:
        return user.subscription
    sub = Subscription(user_id=user.id, plan_id="free", status="active")
    db.add(sub)
    db.commit()
    db.refresh(user)
    return user.subscription


def reset_credits_if_new_period(subscription: Subscription) -> None:
    if not subscription.current_period_end:
        return
    if datetime.utcnow() >= subscription.current_period_end:
        subscription.credits_used = 0


def get_subscription_summary(db: Session, user: User) -> dict:
    if not requires_subscription(user):
        if is_system_owner(user):
            return dict(SYSTEM_OWNER_SUBSCRIPTION)
        return dict(EXEMPT_SUBSCRIPTION)
    sub = ensure_subscription(db, user)
    reset_credits_if_new_period(sub)
    plan = get_plan(sub.plan_id)
    remaining = max(plan.monthly_credits - sub.credits_used, 0)
    return {
        "plan_id": sub.plan_id,
        "plan_name": plan.name,
        "status": sub.status,
        "monthly_credits": plan.monthly_credits,
        "credits_used": sub.credits_used,
        "credits_remaining": remaining,
        "current_period_end": sub.current_period_end,
        "cancel_at_period_end": sub.cancel_at_period_end,
        "is_unlimited": False,
    }


def consume_credit(db: Session, user: User, feature: str, credits: int = 1, detail: str | None = None) -> None:
    if not requires_subscription(user):
        db.add(UsageLog(user_id=user.id, feature=feature, credits=credits, detail=detail))
        db.commit()
        return

    sub = ensure_subscription(db, user)
    if sub.status not in {"active", "trialing"}:
        raise UsageLimitError("Subscription is not active. Please renew your plan.")

    reset_credits_if_new_period(sub)
    plan = get_plan(sub.plan_id)
    if sub.credits_used + credits > plan.monthly_credits:
        raise UsageLimitError(
            f"Monthly credit limit reached ({plan.monthly_credits}). Upgrade your plan to continue."
        )

    sub.credits_used += credits
    db.add(UsageLog(user_id=user.id, feature=feature, credits=credits, detail=detail))
    db.commit()


def activate_plan(
    db: Session,
    user: User,
    plan_id: str,
    stripe_subscription_id: str | None = None,
    period_start: datetime | None = None,
    period_end: datetime | None = None,
    cancel_at_period_end: bool = False,
) -> Subscription:
    if not requires_subscription(user):
        raise ValueError("This account does not require a subscription")

    sub = ensure_subscription(db, user)
    sub.plan_id = plan_id
    sub.status = "active"
    sub.stripe_subscription_id = stripe_subscription_id
    sub.current_period_start = period_start
    sub.current_period_end = period_end
    sub.cancel_at_period_end = cancel_at_period_end
    sub.credits_used = 0
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub


def downgrade_to_free(db: Session, user: User) -> Subscription:
    if not requires_subscription(user):
        raise ValueError("This account does not require a subscription")

    sub = ensure_subscription(db, user)
    sub.plan_id = "free"
    sub.status = "active"
    sub.stripe_subscription_id = None
    sub.current_period_start = None
    sub.current_period_end = None
    sub.cancel_at_period_end = False
    sub.credits_used = min(sub.credits_used, PLANS["free"].monthly_credits)
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub
