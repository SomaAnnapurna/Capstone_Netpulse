from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.database import Base, session_unit_of_work
from app.db.models import AlertRow, DeviceRow
from app.models import DeviceCreate, StatusUpdate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def session_factory(tmp_path: Path):
    engine = create_engine(
        "sqlite:///{}".format(tmp_path / "test-netpulse.db"),
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    yield factory
    engine.dispose()


def make_device(device_id: str = "RTR-201", status: str = "online") -> DeviceCreate:
    return DeviceCreate(
        device_id=device_id,
        name="Branch Router",
        device_type="router",
        ip_address="192.168.20.1",
        status=status,
    )


def test_sqlite_repository_crud_and_persistence_across_sessions(session_factory):
    with session_factory.begin() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        created = service.register(make_device())
        assert created.device_id == "RTR-201"

    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        assert service.get("RTR-201").name == "Branch Router"
        assert service.get_device_summary().online_count == 1

    with session_factory.begin() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        assert service.update_status(
            "RTR-201", StatusUpdate(status="offline")
        ).status == "offline"

    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        assert service.get("RTR-201").status == "offline"
        assert len(service.list_alerts()) == 1


def test_duplicate_and_missing_device_errors(session_factory):
    with session_factory.begin() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register(make_device())

    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        with pytest.raises(DeviceAlreadyExistsError):
            service.register(make_device())
        with pytest.raises(DeviceNotFoundError):
            service.get("MISSING")


def test_repeated_offline_update_creates_only_one_alert(session_factory):
    with session_factory.begin() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register(make_device())
        service.update_status("RTR-201", StatusUpdate(status="offline"))

    with session_factory.begin() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.update_status("RTR-201", StatusUpdate(status="offline"))
        assert len(service.list_alerts()) == 1


def test_failed_unit_of_work_rolls_back_device_and_alert_together(session_factory):
    with session_factory.begin() as session:
        DeviceService(SQLAlchemyDeviceRepository(session)).register(make_device())

    with pytest.raises(RuntimeError, match="injected failure"):
        with session_unit_of_work(session_factory) as session:
            service = DeviceService(SQLAlchemyDeviceRepository(session))
            service.update_status("RTR-201", StatusUpdate(status="offline"))
            raise RuntimeError("injected failure before commit")

    with session_factory() as session:
        assert session.get(DeviceRow, "RTR-201").status == "online"
        assert session.scalars(select(AlertRow)).all() == []


def test_populated_database_summary_and_unique_types(session_factory):
    with session_factory.begin() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register(make_device())
        service.register(
            DeviceCreate(
                device_id="SW-202",
                name="Floor Switch",
                device_type="switch",
                ip_address="192.168.20.2",
                status="online",
            )
        )
        service.update_status("RTR-201", StatusUpdate(status="offline"))
        summary = service.get_device_summary()
        assert summary.total_devices == 2
        assert summary.online_count == 1
        assert summary.offline_count == 1
        assert summary.device_types == ["router", "switch"]
