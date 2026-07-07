from datetime import datetime, timedelta

import stripe
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.domain.models import User
from app.domain.plans import PLANS
from app.services.subscription_service import activate_plan, requires_subscription


def _stripe_enabled(settings: Settings) -> bool:
    if settings.demo_billing:
        return False
    key = settings.stripe_secret_key.strip()
    return bool(key and not key.endswith("..."))


def init_stripe(settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    if settings.stripe_secret_key:
        stripe.api_key = settings.stripe_secret_key


def get_price_id(plan_id: str, settings: Settings | None = None) -> str | None:
    settings = settings or get_settings()
    plan = PLANS.get(plan_id)
    if not plan or not plan.stripe_price_env:
        return None
    return getattr(settings, plan.stripe_price_env, "") or None


def get_or_create_customer(db: Session, user: User, settings: Settings | None = None) -> str:
    settings = settings or get_settings()
    if user.stripe_customer_id:
        return user.stripe_customer_id

    if not _stripe_enabled(settings):
        user.stripe_customer_id = f"demo_cus_{user.id}"
        db.commit()
        return user.stripe_customer_id

    init_stripe(settings)
    customer = stripe.Customer.create(
        email=user.email,
        name=user.full_name,
        metadata={"user_id": str(user.id)},
    )
    user.stripe_customer_id = customer.id
    db.commit()
    return customer.id


def create_checkout_session(db: Session, user: User, plan_id: str) -> dict:
    if not requires_subscription(user):
        raise ValueError("This account does not require a subscription")

    settings = get_settings()
    plan = PLANS.get(plan_id)
    if not plan or plan_id == "free":
        raise ValueError("Invalid paid plan")

    if not _stripe_enabled(settings) and settings.demo_billing:
        period_start = datetime.utcnow()
        period_end = period_start + timedelta(days=30)
        activate_plan(
            db,
            user,
            plan_id=plan_id,
            stripe_subscription_id=f"demo_sub_{user.id}_{plan_id}",
            period_start=period_start,
            period_end=period_end,
        )
        return {
            "mode": "demo",
            "message": f"Demo subscription activated: {plan.name}",
            "redirect_url": "/dashboard?subscribed=1",
        }

    price_id = get_price_id(plan_id, settings)
    if not price_id:
        raise ValueError("Stripe price ID is not configured for this plan")

    init_stripe(settings)
    customer_id = get_or_create_customer(db, user, settings)
    session = stripe.checkout.Session.create(
        mode="subscription",
        customer=customer_id,
        line_items=[{"price": price_id, "quantity": 1}],
        success_url=f"{settings.frontend_url}/dashboard?subscribed=1",
        cancel_url=f"{settings.frontend_url}/pricing?canceled=1",
        metadata={"user_id": str(user.id), "plan_id": plan_id},
        subscription_data={"metadata": {"user_id": str(user.id), "plan_id": plan_id}},
    )
    return {"mode": "stripe", "checkout_url": session.url}


def create_billing_portal_session(user: User) -> dict:
    if not requires_subscription(user):
        return {"mode": "exempt", "message": "This account has unlimited access without a subscription."}

    settings = get_settings()
    if not _stripe_enabled(settings) and settings.demo_billing:
        return {"mode": "demo", "message": "Demo mode: manage plan from the pricing page."}

    if not user.stripe_customer_id:
        raise ValueError("No billing account found")

    init_stripe(settings)
    session = stripe.billing_portal.Session.create(
        customer=user.stripe_customer_id,
        return_url=f"{settings.frontend_url}/dashboard",
    )
    return {"mode": "stripe", "portal_url": session.url}


def sync_subscription_from_stripe(db: Session, stripe_subscription: dict) -> None:
    metadata = stripe_subscription.get("metadata", {})
    user_id = metadata.get("user_id")
    plan_id = metadata.get("plan_id", "starter")
    if not user_id:
        return

    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        return

    status = stripe_subscription.get("status", "active")
    if status in {"canceled", "unpaid", "incomplete_expired"}:
        from app.services.subscription_service import downgrade_to_free

        downgrade_to_free(db, user)
        return

    activate_plan(
        db,
        user,
        plan_id=plan_id,
        stripe_subscription_id=stripe_subscription.get("id"),
        period_start=datetime.utcfromtimestamp(stripe_subscription["current_period_start"]),
        period_end=datetime.utcfromtimestamp(stripe_subscription["current_period_end"]),
        cancel_at_period_end=bool(stripe_subscription.get("cancel_at_period_end")),
    )
