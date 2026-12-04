from __future__ import annotations

from collections.abc import Generator
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.db.database import Base, get_session, session_unit_of_work
from app.db.models import UserRow
from app.main import app
from app.models import UserResponse
from app.security import create_access_token, hash_password
from scripts.seed_users import seed_demo_users

TEST_SECRET = "test-only-signing-key-at-least-32-bytes"
ADMIN_PASSWORD = "Admin-example-password-123!"
VIEWER_PASSWORD = "Viewer-example-password-456!"


@pytest.fixture
def auth_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[tuple[TestClient, sessionmaker], None, None]:
    engine = create_engine(
        "sqlite:///{}".format(tmp_path / "auth-test.db"),
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr("app.security.JWT_SECRET_KEY", TEST_SECRET)
    with session_unit_of_work(factory) as session:
        session.add_all(
            [
                UserRow(
                    username="test-admin",
                    hashed_password=hash_password(ADMIN_PASSWORD),
                    role="admin",
                    is_active=True,
                ),
                UserRow(
                    username="test-viewer",
                    hashed_password=hash_password(VIEWER_PASSWORD),
                    role="viewer",
                    is_active=True,
                ),
                UserRow(
                    username="inactive-viewer",
                    hashed_password=hash_password(VIEWER_PASSWORD),
                    role="viewer",
                    is_active=False,
                ),
            ]
        )

    def override_get_session():
        with session_unit_of_work(factory) as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    try:
        yield TestClient(app), factory
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def login(client: TestClient, username: str, password: str) -> str:
    response = client.post("/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]


def test_login_issues_expiring_token_and_me_is_safe(auth_env) -> None:
    client, _ = auth_env
    response = client.post(
        "/auth/login", json={"username": "test-admin", "password": ADMIN_PASSWORD}
    )
    assert response.status_code == 200
    assert set(response.json()) == {"access_token", "token_type", "expires_in"}
    assert response.json()["token_type"] == "bearer"
    assert response.json()["expires_in"] == 1800
    claims = jwt.decode(response.json()["access_token"], TEST_SECRET, algorithms=["HS256"])
    assert claims["sub"] == "test-admin"
    assert claims["exp"] - claims["iat"] == 1800

    profile = client.get(
        "/auth/me", headers={"Authorization": f"Bearer {response.json()['access_token']}"}
    )
    assert profile.status_code == 200
    assert profile.json()["username"] == "test-admin"
    assert profile.json()["role"] == "admin"
    assert "hashed_password" not in profile.json()
    assert "password" not in profile.json()
    UserResponse.model_validate(profile.json())


def test_invalid_and_unknown_user_login_are_generic_401(auth_env) -> None:
    client, _ = auth_env
    known = client.post(
        "/auth/login", json={"username": "test-admin", "password": "wrong-password"}
    )
    unknown = client.post(
        "/auth/login", json={"username": "not-a-user", "password": "wrong-password"}
    )
    assert known.status_code == unknown.status_code == 401
    assert known.json() == unknown.json() == {"detail": "Invalid username or password"}
    assert known.headers["www-authenticate"] == "Bearer"

    with auth_env[1].begin() as session:
        user = session.scalar(select(UserRow).where(UserRow.username == "test-admin"))
        user.hashed_password = "not-an-argon2-hash"
    malformed = client.post(
        "/auth/login", json={"username": "test-admin", "password": ADMIN_PASSWORD}
    )
    assert malformed.status_code == 401
    assert malformed.json() == known.json()

    oversized = "DO-NOT-ECHO-" + ("x" * 1024)
    invalid = client.post(
        "/auth/login", json={"username": "test-admin", "password": oversized}
    )
    assert invalid.status_code == 422
    assert "DO-NOT-ECHO" not in invalid.text


def test_protected_read_and_admin_viewer_write_matrix(auth_env) -> None:
    client, _ = auth_env
    assert client.get("/health").status_code == 200
    missing = client.get("/devices")
    assert missing.status_code == 401
    assert missing.headers["www-authenticate"] == "Bearer"
    assert client.get("/analytics/devices").status_code == 401

    viewer_token = login(client, "test-viewer", VIEWER_PASSWORD)
    viewer_headers = {"Authorization": f"Bearer {viewer_token}"}
    assert client.get("/devices", headers=viewer_headers).status_code == 200
    assert client.get("/alerts", headers=viewer_headers).status_code == 200
    assert client.get("/analytics/devices", headers=viewer_headers).status_code == 200
    payload = {
        "device_id": "AUTH-ADMIN-1",
        "name": "Admin Only Router",
        "device_type": "router",
        "ip_address": "192.0.2.45",
    }
    assert client.post("/devices", json=payload, headers=viewer_headers).status_code == 403
    assert client.patch(
        "/devices/AUTH-ADMIN-1/status", json={"status": "offline"}, headers=viewer_headers
    ).status_code == 403

    admin_token = login(client, "test-admin", ADMIN_PASSWORD)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    created = client.post("/devices", json=payload, headers=admin_headers)
    assert created.status_code == 201
    changed = client.patch(
        "/devices/AUTH-ADMIN-1/status", json={"status": "offline"}, headers=admin_headers
    )
    assert changed.status_code == 200
    assert changed.json()["status"] == "offline"


def test_missing_expired_tampered_inactive_and_deleted_tokens_return_401(auth_env) -> None:
    client, factory = auth_env
    assert client.get("/devices").status_code == 401
    assert client.get("/devices", headers={"Authorization": "Bearer invalid"}).status_code == 401
    valid = login(client, "test-admin", ADMIN_PASSWORD)
    tampered = valid[:-1] + ("a" if valid[-1] != "a" else "b")
    assert client.get("/devices", headers={"Authorization": f"Bearer {tampered}"}).status_code == 401

    now = datetime.now(timezone.utc)
    expired = jwt.encode(
        {"sub": "test-admin", "iat": now - timedelta(minutes=5), "exp": now - timedelta(minutes=1)},
        TEST_SECRET,
        algorithm="HS256",
    )
    assert client.get("/devices", headers={"Authorization": f"Bearer {expired}"}).status_code == 401

    inactive_token, _ = create_access_token("inactive-viewer")
    assert client.get("/devices", headers={"Authorization": f"Bearer {inactive_token}"}).status_code == 401
    deleted_token, _ = create_access_token("deleted-viewer")
    with session_unit_of_work(factory) as session:
        session.add(
            UserRow(
                username="deleted-viewer",
                hashed_password="unused",
                role="viewer",
                is_active=True,
            )
        )
    with session_unit_of_work(factory) as session:
        user = session.scalar(select(UserRow).where(UserRow.username == "deleted-viewer"))
        session.delete(user)
    assert client.get("/devices", headers={"Authorization": f"Bearer {deleted_token}"}).status_code == 401


def test_user_username_is_unique_role_is_constrained_and_response_excludes_hash(auth_env) -> None:
    _, factory = auth_env
    with pytest.raises(IntegrityError):
        with factory.begin() as session:
            session.add(
                UserRow(
                    username="test-admin",
                    hashed_password="unused",
                    role="viewer",
                    is_active=True,
                )
            )
    with pytest.raises(IntegrityError):
        with factory.begin() as session:
            session.add(
                UserRow(
                    username="unsupported-role",
                    hashed_password="unused",
                    role="owner",
                    is_active=True,
                )
            )
    with factory() as session:
        user = session.scalar(select(UserRow).where(UserRow.username == "test-viewer"))
        response = UserResponse.model_validate(user).model_dump()
    assert response["role"] == "viewer"
    assert "hashed_password" not in response


def test_demo_user_seed_is_idempotent_and_does_not_replace_passwords(auth_env) -> None:
    client, factory = auth_env
    passwords = {
        "DEMO_ADMIN_PASSWORD": "Seed-admin-example-123!",
        "DEMO_VIEWER_PASSWORD": "Seed-viewer-example-456!",
    }
    with session_unit_of_work(factory) as session:
        assert seed_demo_users(session, passwords) == (2, 0)
    with session_unit_of_work(factory) as session:
        assert seed_demo_users(
            session,
            {"DEMO_ADMIN_PASSWORD": "Changed-admin-password!", "DEMO_VIEWER_PASSWORD": "Changed-viewer-password!"},
        ) == (0, 2)
    login_token = login(client, "netpulse-admin", passwords["DEMO_ADMIN_PASSWORD"])
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {login_token}"}).json()["role"] == "admin"


def test_cors_allowlist_and_security_headers(auth_env) -> None:
    client, _ = auth_env
    response = client.options(
        "/devices",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"

    denied = client.get("/health", headers={"Origin": "https://untrusted.example"})
    assert "access-control-allow-origin" not in denied.headers
    assert denied.headers["x-content-type-options"] == "nosniff"
    assert denied.headers["x-frame-options"] == "DENY"
    assert denied.headers["referrer-policy"] == "strict-origin-when-cross-origin"
