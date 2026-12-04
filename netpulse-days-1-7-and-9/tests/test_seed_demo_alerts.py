from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import AlertRow, DeviceRow
from scripts.cleanup_demo_alerts import cleanup_demo_alerts
from scripts.seed_demo_alerts import DEMO_ALERTS, seed_demo_alerts


def test_demo_alert_seed_is_idempotent_and_cleanup_is_marker_scoped(tmp_path: Path) -> None:
    engine = create_engine(
        "sqlite:///{}".format(tmp_path / "demo-alerts-test.db"),
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    device_ids = {device_id for _, device_id, _, _ in DEMO_ALERTS}
    with factory.begin() as session:
        session.add_all(
            [
                DeviceRow(
                    device_id=device_id,
                    name=device_id,
                    device_type="router" if device_id.startswith(("RTR", "DEMO-RTR")) else "switch",
                    ip_address="192.0.2.11",
                    status="offline",
                )
                for device_id in device_ids
            ]
        )
        session.add(
            AlertRow(
                device_id="RTR-301",
                message="Existing learner alert stays intact",
                timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc),
            )
        )

    try:
        assert seed_demo_alerts(factory) == (4, 0)
        assert seed_demo_alerts(factory) == (0, 4)
        with factory() as session:
            rows = session.scalars(select(AlertRow).order_by(AlertRow.id)).all()
            assert len(rows) == 5
            assert rows[0].message == "Existing learner alert stays intact"

        assert cleanup_demo_alerts(session_factory=factory) == 4
        with factory() as session:
            assert session.scalar(select(AlertRow.message).where(AlertRow.id == 1)) == (
                "Existing learner alert stays intact"
            )

        assert cleanup_demo_alerts(apply=True, session_factory=factory) == 4
        with factory() as session:
            messages = session.scalars(select(AlertRow.message)).all()
            assert messages == ["Existing learner alert stays intact"]
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
