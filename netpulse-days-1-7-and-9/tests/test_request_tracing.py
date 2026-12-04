from __future__ import annotations

import json
import logging
from io import StringIO
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base, get_session, session_unit_of_work
from app.db.models import UserRow
from app.logging_config import configure_logging, redact_sensitive_fields
from app.main import app
from app.dependencies import get_device_service
from app.security import create_access_token


@pytest.fixture
def log_stream() -> Generator[StringIO, None, None]:
    configure_logging()
    stream = StringIO()
    app_logger = logging.getLogger("app")
    handler = logging.StreamHandler(stream)
    handler.setFormatter(app_logger.handlers[0].formatter)
    app_logger.addHandler(handler)
    try:
        yield stream
    finally:
        app_logger.removeHandler(handler)


@pytest.fixture
def client(tmp_path: Path, log_stream: StringIO, monkeypatch) -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite:///{}".format(tmp_path / "tracing-test.db"),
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
        # Avoid app startup so the test never creates or touches netpulse.db.
        test_client = TestClient(app)
        token, _ = create_access_token("test-admin")
        test_client.headers.update({"Authorization": f"Bearer {token}"})
        yield test_client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def create_router(client: TestClient, device_id: str = "TRACE-101"):
    return client.post(
        "/devices",
        json={
            "device_id": device_id,
            "name": "Trace Router",
            "device_type": "router",
            "ip_address": "192.168.41.1",
            "status": "online",
        },
    )


def test_request_id_generated_supplied_and_invalid(client: TestClient) -> None:
    generated = client.get("/health")
    assert generated.status_code == 200
    assert len(generated.headers["X-Request-ID"]) == 32
    assert generated.headers["X-Request-ID"].isalnum()

    supplied = client.get("/health", headers={"X-Request-ID": "lab-trace-101"})
    assert supplied.headers["X-Request-ID"] == "lab-trace-101"

    invalid = client.get("/health", headers={"X-Request-ID": "bad id?"})
    assert invalid.headers["X-Request-ID"] != "bad id?"
    assert len(invalid.headers["X-Request-ID"]) == 32


def test_json_business_events_share_request_id_and_alert_is_unique(
    client: TestClient, log_stream: StringIO
) -> None:
    registered = create_router(client)
    assert registered.status_code == 201
    register_id = registered.headers["X-Request-ID"]

    response = client.patch(
        "/devices/TRACE-101/status",
        json={"status": "offline"},
        headers={"X-Request-ID": "lab-trace-401"},
    )
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "lab-trace-401"
    repeated = client.patch(
        "/devices/TRACE-101/status",
        json={"status": "offline"},
        headers={"X-Request-ID": "lab-trace-402"},
    )
    assert repeated.status_code == 200
    assert len(client.get("/alerts").json()) == 1

    records = [
        json.loads(line)
        for line in log_stream.getvalue().splitlines()
        if line.startswith("{")
    ]
    registration_records = [r for r in records if r.get("request_id") == register_id]
    assert {r["event"] for r in registration_records} >= {
        "device_registration_requested",
        "device_registered",
        "request_completed",
    }
    patch_records = [r for r in records if r.get("request_id") == "lab-trace-401"]
    assert {r["event"] for r in patch_records} >= {
        "device_status_changed",
        "offline_alert_created",
        "request_completed",
    }
    for record in patch_records:
        assert record["level"] in {"info", "warning", "error"}
        assert "timestamp" in record
    completion = next(r for r in patch_records if r["event"] == "request_completed")
    assert completion["status_code"] == 200
    assert isinstance(completion["duration_ms"], (float, int))


def test_handled_domain_error_has_one_warning_and_completed_status(
    client: TestClient, log_stream: StringIO
) -> None:
    response = client.get(
        "/devices/unknown-404", headers={"X-Request-ID": "lab-trace-301"}
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "Device 'unknown-404' not found"}
    assert response.headers["X-Request-ID"] == "lab-trace-301"

    records = [
        json.loads(line)
        for line in log_stream.getvalue().splitlines()
        if line.startswith("{")
    ]
    matching = [r for r in records if r.get("request_id") == "lab-trace-301"]
    warnings = [r for r in matching if r["level"] == "warning"]
    assert len(warnings) == 1
    assert warnings[0]["event"] == "device_not_found"
    assert warnings[0]["device_id"] == "unknown-404"
    completion = next(r for r in matching if r["event"] == "request_completed")
    assert completion["status_code"] == 404


def test_duplicate_and_validation_responses_keep_request_ids(client: TestClient) -> None:
    first = create_router(client, "TRACE-409")
    assert first.status_code == 201
    duplicate = client.post(
        "/devices",
        json={
            "device_id": "TRACE-409",
            "name": "Trace Router",
            "device_type": "router",
            "ip_address": "192.168.41.1",
            "status": "online",
        },
        headers={"X-Request-ID": "trace-duplicate"},
    )
    assert duplicate.status_code == 409
    assert duplicate.headers["X-Request-ID"] == "trace-duplicate"

    invalid = client.patch(
        "/devices/TRACE-409/status",
        json={"status": "broken"},
        headers={"X-Request-ID": "trace-invalid"},
    )
    assert invalid.status_code == 422
    assert invalid.headers["X-Request-ID"] == "trace-invalid"


def test_unexpected_error_is_safe_and_retains_request_id(
    client: TestClient, log_stream: StringIO
) -> None:
    def fail_service():
        raise RuntimeError("safe test failure")

    app.dependency_overrides[get_device_service] = fail_service
    try:
        error_client = TestClient(app, raise_server_exceptions=False)
        error_client.headers.update(client.headers)
        response = error_client.get("/devices", headers={"X-Request-ID": "trace-error-500"})
    finally:
        app.dependency_overrides.pop(get_device_service, None)

    assert response.status_code == 500
    assert response.text == "Internal Server Error"
    assert response.headers["X-Request-ID"] == "trace-error-500"
    records = [
        json.loads(line) for line in log_stream.getvalue().splitlines() if line.startswith("{")
    ]
    matching = [r for r in records if r.get("request_id") == "trace-error-500"]
    assert {r["event"] for r in matching} >= {"request_failed", "request_completed"}
    completion = next(r for r in matching if r["event"] == "request_completed")
    assert completion["status_code"] == 500


def test_device_list_filters_sorting_and_pagination(client: TestClient) -> None:
    assert create_router(client, "TRACE-103").status_code == 201
    assert create_router(client, "TRACE-101").status_code == 201
    switch = client.post(
        "/devices",
        json={
            "device_id": "TRACE-102",
            "name": "Cisco Floor Switch",
            "device_type": "switch",
            "ip_address": "192.168.41.2",
            "status": "offline",
        },
    )
    assert switch.status_code == 201

    all_devices = client.get("/devices")
    assert [row["device_id"] for row in all_devices.json()] == [
        "TRACE-101", "TRACE-102", "TRACE-103"
    ]
    assert [row["device_id"] for row in client.get("/devices?status=offline").json()] == [
        "TRACE-102"
    ]
    assert [row["device_id"] for row in client.get("/devices?device_type=router").json()] == [
        "TRACE-101", "TRACE-103"
    ]
    assert [row["device_id"] for row in client.get("/devices?search=Cisco").json()] == [
        "TRACE-102"
    ]
    assert [row["device_id"] for row in client.get("/devices?limit=1&offset=1").json()] == [
        "TRACE-102"
    ]
    assert len(client.get("/devices?offset=1").json()) == 2
    for query in ("limit=0", "limit=101", "offset=-1"):
        assert client.get("/devices?" + query).status_code == 422


def test_redaction_masks_exact_sensitive_field_names() -> None:
    rendered = redact_sensitive_fields(
        None,
        "info",
        {
            "event": "demo",
            "token": "DEMO-DO-NOT-USE",
            "access_token": "DEMO-ACCESS-TOKEN",
            "hashed_password": "DEMO-HASH",
            "API_KEY": "DEMO-ALSO-FAKE",
            "Device_ID": "RTR-TEST",
        },
    )
    encoded = json.dumps(rendered)
    assert "DEMO-DO-NOT-USE" not in encoded
    assert "DEMO-ACCESS-TOKEN" not in encoded
    assert "DEMO-HASH" not in encoded
    assert rendered["token"] == "***"
    assert rendered["access_token"] == "***"
    assert rendered["hashed_password"] == "***"
    assert rendered["API_KEY"] == "***"
    assert rendered["Device_ID"] == "RTR-TEST"
