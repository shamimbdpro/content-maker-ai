from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class SubscriptionOut(BaseModel):
    plan_id: str
    plan_name: str
    status: str
    monthly_credits: int
    credits_used: int
    credits_remaining: int
    current_period_end: datetime | None
    cancel_at_period_end: bool


class UserRoleOut(BaseModel):
    id: int
    name: str
    description: str | None = None


class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: UserRoleOut
    subscription: SubscriptionOut


class CheckoutRequest(BaseModel):
    plan_id: str


class TranscribeRequest(BaseModel):
    url: str = Field(min_length=10)
    language: str = Field(default="bn", description="bn, en, hi, or auto")


class YouTubeTranslateRequest(BaseModel):
    url: str = Field(min_length=10)


class AdminUserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    is_active: bool | None = None
    user_role_id: int | None = None
    subscription_required: bool | None = None


class AdminSubscriptionUpdate(BaseModel):
    plan_id: str | None = None
    status: str | None = Field(default=None, max_length=50)
    credits_used: int | None = Field(default=None, ge=0)


class UsageLogOut(BaseModel):
    feature: str
    credits: int
    detail: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
