from __future__ import annotations

from collections.abc import Generator
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base, get_session, session_unit_of_work
from app.db.models import AlertRow, UserRow
from app.main import app
from app.security import create_access_token


@pytest.fixture
def analytics_env(tmp_path: Path, monkeypatch) -> Generator[tuple[TestClient, sessionmaker], None, None]:
    engine = create_engine(
        "sqlite:///{}".format(tmp_path / "analytics-test.db"),
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr("app.security.JWT_SECRET_KEY", "test-only-signing-key-at-least-32-bytes")
    with session_unit_of_work(factory) as session:
        session.add(
            UserRow(
                username="test-admin",
                hashed_password="unused-in-this-fixture",
                role="admin",
                is_active=True,
            )
        )

    def override_get_session():
        with session_unit_of_work(factory) as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    try:
        # Avoid the application lifespan so tests never touch netpulse.db.
        client = TestClient(app)
        token, _ = create_access_token("test-admin")
        client.headers.update({"Authorization": f"Bearer {token}"})
        yield client, factory
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_empty_analytics_returns_zero_counts_and_empty_collections(analytics_env) -> None:
    client, _ = analytics_env
    response = client.get("/analytics/devices")
    assert response.status_code == 200
    assert response.json() == {
        "total_devices": 0,
        "online_devices": 0,
        "offline_devices": 0,
        "devices_by_type": [],
        "total_alerts": 0,
        "alerts_by_device": [],
        "repeated_alert_devices": [],
        "latest_alerts": [],
    }


def test_endpoint_group_by_joins_having_and_latest_alert_query(analytics_env) -> None:
    client, factory = analytics_env
    for device_id, device_type, status in (
        ("RTR-A", "router", "online"),
        ("RTR-B", "router", "offline"),
        ("SW-C", "switch", "online"),
    ):
        response = client.post(
            "/devices",
            json={
                "device_id": device_id,
                "name": "{} device".format(device_id),
                "device_type": device_type,
                "ip_address": "192.0.2.10",
                "status": status,
            },
        )
        assert response.status_code == 201

    # Direct inserts allow repeat alerts without changing device state or invoking
    # the normal one-alert-per-offline-transition business rule.
    with factory.begin() as session:
        session.add_all(
            [
                AlertRow(
                    device_id="RTR-A",
                    message="first alert",
                    timestamp=datetime(2026, 1, 1, 12, 1, tzinfo=timezone.utc),
                ),
                AlertRow(
                    device_id="RTR-A",
                    message="repeat alert",
                    timestamp=datetime(2026, 1, 1, 12, 2, tzinfo=timezone.utc),
                ),
                AlertRow(
                    device_id="RTR-B",
                    message="later alert",
                    timestamp=datetime(2026, 1, 1, 12, 3, tzinfo=timezone.utc),
                ),
            ]
        )

    response = client.get("/analytics/devices")
    assert response.status_code == 200
    data = response.json()
    assert (data["total_devices"], data["online_devices"], data["offline_devices"]) == (3, 2, 1)
    assert data["devices_by_type"] == [
        {"device_type": "router", "total_devices": 2, "online_devices": 1, "offline_devices": 1},
        {"device_type": "switch", "total_devices": 1, "online_devices": 1, "offline_devices": 0},
    ]
    assert data["total_alerts"] == 3
    assert {row["device_id"]: row["alert_count"] for row in data["alerts_by_device"]} == {
        "RTR-A": 2,
        "RTR-B": 1,
        "SW-C": 0,
    }
    assert data["repeated_alert_devices"] == [
        {"device_id": "RTR-A", "device_name": "RTR-A device", "alert_count": 2}
    ]
    assert [row["device_id"] for row in data["latest_alerts"]] == [
        "RTR-B",
        "RTR-A",
        "RTR-A",
    ]
    assert data["latest_alerts"][0]["device_name"] == "RTR-B device"

