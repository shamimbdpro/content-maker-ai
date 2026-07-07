SYSTEM_ADMIN_ROLE_ID = 1
USER_ROLE_ID = 2
DEFAULT_USER_ROLE_ID = USER_ROLE_ID
SYSTEM_OWNER_USER_ID = 1


def is_system_owner(user: object) -> bool:
    user_id = user if isinstance(user, int) else getattr(user, "id", None)
    return user_id == SYSTEM_OWNER_USER_ID
