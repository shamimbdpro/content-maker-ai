from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.security.deps import get_current_user
from app.domain.models import User
from app.domain.schemas import CheckoutRequest
from app.services.stripe_service import create_billing_portal_session, create_checkout_session

router = APIRouter(prefix="/api/billing", tags=["billing"])


@router.post("/checkout")
def checkout(payload: CheckoutRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    try:
        return create_checkout_session(db, user, payload.plan_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/portal")
def billing_portal(user: User = Depends(get_current_user)):
    try:
        return create_billing_portal_session(user)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
