import stripe
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.domain.models import User
from app.services.stripe_service import init_stripe, sync_subscription_from_stripe
from app.services.subscription_service import activate_plan, downgrade_to_free

router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])


@router.post("/stripe")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    settings = get_settings()
    if not settings.stripe_secret_key:
        raise HTTPException(status_code=400, detail="Stripe is not configured")

    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    init_stripe(settings)

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, settings.stripe_webhook_secret)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid payload") from exc
    except stripe.error.SignatureVerificationError as exc:
        raise HTTPException(status_code=400, detail="Invalid signature") from exc

    event_type = event["type"]
    data = event["data"]["object"]

    if event_type == "checkout.session.completed":
        metadata = data.get("metadata", {})
        user_id = metadata.get("user_id")
        plan_id = metadata.get("plan_id", "starter")
        subscription_id = data.get("subscription")
        if user_id:
            user = db.query(User).filter(User.id == int(user_id)).first()
            if user and subscription_id:
                sub = stripe.Subscription.retrieve(subscription_id)
                sync_subscription_from_stripe(db, sub)

    elif event_type in {"customer.subscription.updated", "customer.subscription.created"}:
        sync_subscription_from_stripe(db, data)

    elif event_type == "customer.subscription.deleted":
        metadata = data.get("metadata", {})
        user_id = metadata.get("user_id")
        if user_id:
            user = db.query(User).filter(User.id == int(user_id)).first()
            if user:
                downgrade_to_free(db, user)

    elif event_type == "invoice.paid":
        subscription_id = data.get("subscription")
        if subscription_id:
            sub = stripe.Subscription.retrieve(subscription_id)
            sync_subscription_from_stripe(db, sub)

    return {"received": True}
