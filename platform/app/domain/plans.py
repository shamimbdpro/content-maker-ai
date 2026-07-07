from dataclasses import dataclass


@dataclass(frozen=True)
class Plan:
    id: str
    name: str
    price_label: str
    monthly_credits: int
    stripe_price_env: str | None
    features: tuple[str, ...]


PLANS: dict[str, Plan] = {
    "free": Plan(
        id="free",
        name="Free",
        price_label="$0/mo",
        monthly_credits=5,
        stripe_price_env=None,
        features=(
            "5 AI credits per month",
            "YouTube → Bangla translation",
            "Basic support",
        ),
    ),
    "starter": Plan(
        id="starter",
        name="Starter",
        price_label="$9/mo",
        monthly_credits=50,
        stripe_price_env="stripe_price_starter",
        features=(
            "50 AI credits per month",
            "YouTube → Bangla translation",
            "Priority processing",
            "Email support",
        ),
    ),
    "pro": Plan(
        id="pro",
        name="Pro",
        price_label="$29/mo",
        monthly_credits=500,
        stripe_price_env="stripe_price_pro",
        features=(
            "500 AI credits per month",
            "All AI tools",
            "API access",
            "Priority support",
        ),
    ),
}


def get_plan(plan_id: str) -> Plan:
    return PLANS.get(plan_id, PLANS["free"])
