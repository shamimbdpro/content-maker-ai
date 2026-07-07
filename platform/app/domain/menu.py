"""App sidebar menu — ElevenLabs-style module navigation."""

from dataclasses import dataclass

from app.domain.models import User
from app.domain.roles import SYSTEM_ADMIN_ROLE_ID
from app.services.subscription_service import requires_subscription


@dataclass(frozen=True)
class MenuItem:
    id: str
    label: str
    href: str
    icon: str
    description: str = ""


@dataclass(frozen=True)
class MenuSection:
    title: str
    items: tuple[MenuItem, ...]


APP_MENU: tuple[MenuSection, ...] = (
    MenuSection(
        title="Overview",
        items=(
            MenuItem("dashboard", "Home", "/dashboard", "home", "Usage & stats"),
        ),
    ),
    MenuSection(
        title="AI Products",
        items=(
            MenuItem(
                "transcribe",
                "Speech to Text",
                "/tools/transcribe",
                "mic",
                "Scribe — transcribe audio",
            ),
            MenuItem(
                "translate",
                "Translation",
                "/tools/youtube",
                "translate",
                "YouTube → Bangla",
            ),
            MenuItem(
                "image_to_video",
                "Image to Video",
                "/tools/image-to-video",
                "video",
                "Animate image with AI",
            ),
        ),
    ),
    MenuSection(
        title="Account",
        items=(
            MenuItem("pricing", "Subscription", "/pricing", "card", "Plans & billing"),
        ),
    ),
)

ADMIN_MENU: tuple[MenuSection, ...] = (
    MenuSection(
        title="Administration",
        items=(
            MenuItem("admin", "Admin home", "/admin", "shield", "Business overview"),
            MenuItem("admin_users", "Users", "/admin/users", "users", "Manage accounts"),
            MenuItem("admin_subscriptions", "Subscriptions", "/admin/subscriptions", "card", "Plans & credits"),
        ),
    ),
)


def _menu_without_subscription(menu: tuple[MenuSection, ...]) -> tuple[MenuSection, ...]:
    sections: list[MenuSection] = []
    for section in menu:
        items = tuple(item for item in section.items if item.id != "pricing")
        if items:
            sections.append(MenuSection(title=section.title, items=items))
    return tuple(sections)


def get_app_menu(user: User | None) -> tuple[MenuSection, ...]:
    menu = APP_MENU
    if user and not requires_subscription(user):
        menu = _menu_without_subscription(menu)
    if user and user.user_role_id == SYSTEM_ADMIN_ROLE_ID:
        return menu + ADMIN_MENU
    return menu
