from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Content Maker AI"
    brand_name: str = "Content Maker AI"
    brand_domain: str = "content-maker-ai.com"
    secret_key: str = "change-me-in-production-use-openssl-rand-hex-32"
    database_url: str = "sqlite:///./data/app.db"
    frontend_url: str = "http://localhost:8000"

    stripe_secret_key: str = ""
    stripe_publishable_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_price_starter: str = ""
    stripe_price_pro: str = ""

    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7

    demo_billing: bool = True

    replicate_api_token: str = ""
    replicate_image_to_video_model: str = "kwaivgi/kling-v1.6-standard"
    image_to_video_demo: bool = True
    image_to_video_duration: int = 5
    image_to_video_credits: int = 3


@lru_cache
def get_settings() -> Settings:
    return Settings()
