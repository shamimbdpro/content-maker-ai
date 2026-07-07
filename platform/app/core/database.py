from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


class Base(DeclarativeBase):
    pass


settings = get_settings()
database_url = settings.database_url
if database_url.startswith("sqlite"):
    if database_url.endswith("app.db") or database_url.startswith("sqlite:///./"):
        db_path = DATA_DIR / "app.db"
    else:
        db_path = Path(database_url.replace("sqlite:///", ""))
    database_url = f"sqlite:///{db_path.resolve()}"

connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
engine = create_engine(database_url, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _seed_user_roles(db: Session) -> None:
    from app.domain.models import UserRole
    from app.domain.roles import SYSTEM_ADMIN_ROLE_ID, USER_ROLE_ID

    defaults = [
        UserRole(id=SYSTEM_ADMIN_ROLE_ID, name="system_admin", description="System administrator"),
        UserRole(id=USER_ROLE_ID, name="user", description="Standard user"),
    ]
    for role in defaults:
        if db.get(UserRole, role.id) is None:
            db.add(role)
    db.commit()


def _ensure_users_role_column() -> None:
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return
    if "user_role_id" in {column["name"] for column in inspector.get_columns("users")}:
        return

    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE users ADD COLUMN user_role_id INT NOT NULL DEFAULT 2"))
        conn.execute(text("CREATE INDEX ix_users_user_role_id ON users (user_role_id)"))
        conn.execute(
            text(
                "ALTER TABLE users ADD CONSTRAINT fk_users_user_role_id "
                "FOREIGN KEY (user_role_id) REFERENCES user_roles (id)"
            )
        )


def _ensure_users_subscription_required_column() -> None:
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return
    if "subscription_required" in {column["name"] for column in inspector.get_columns("users")}:
        return

    with engine.begin() as conn:
        conn.execute(
            text("ALTER TABLE users ADD COLUMN subscription_required TINYINT(1) NOT NULL DEFAULT 1")
        )
        conn.execute(text("UPDATE users SET subscription_required = 0 WHERE id = 1"))


def init_db() -> None:
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        _seed_user_roles(db)
    finally:
        db.close()

    _ensure_users_role_column()
    _ensure_users_subscription_required_column()
