"""Create the local admin and viewer accounts without overwriting existing users."""

from __future__ import annotations

import os

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.database import SessionLocal, create_schema, session_unit_of_work
from app.db.models import UserRow
from app.security import hash_password

DEMO_USERS = (
    ("netpulse-admin", "admin", "DEMO_ADMIN_PASSWORD"),
    ("netpulse-viewer", "viewer", "DEMO_VIEWER_PASSWORD"),
)


def seed_demo_users(session: Session, passwords: dict[str, str]) -> tuple[int, int]:
    created = skipped = 0
    for username, role, password_key in DEMO_USERS:
        if session.scalar(select(UserRow).where(UserRow.username == username)) is not None:
            skipped += 1
            continue
        password = passwords.get(password_key, "")
        if len(password) < 12:
            raise ValueError(f"Set {password_key} to a password with at least 12 characters.")
        session.add(
            UserRow(
                username=username,
                role=role,
                hashed_password=hash_password(password),
                is_active=True,
            )
        )
        created += 1
    session.flush()
    return created, skipped


def main() -> None:
    create_schema()
    passwords = {
        key: os.getenv(key, "")
        for _, _, key in DEMO_USERS
    }
    with session_unit_of_work(SessionLocal) as session:
        created, skipped = seed_demo_users(session, passwords)
        current_total = session.scalar(select(func.count()).select_from(UserRow)) or 0
    print(f"User seed complete: created={created}, skipped={skipped}, current_total={current_total}")


if __name__ == "__main__":
    main()
