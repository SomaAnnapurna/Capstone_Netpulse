from __future__ import annotations

from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import DeviceRow
from scripts.seed_devices import SEED_ROWS, seed_demo_devices


def test_seed_is_idempotent_and_does_not_overwrite_matches(tmp_path: Path) -> None:
    engine = create_engine(
        "sqlite:///{}".format(tmp_path / "seed-test.db"),
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    try:
        with factory.begin() as session:
            session.add(
                DeviceRow(
                    device_id="CUSTOM-ID",
                    name=SEED_ROWS[0][0],
                    device_type="router",
                    ip_address=SEED_ROWS[0][2],
                    status="offline",
                )
            )

        with factory.begin() as session:
            assert seed_demo_devices(session) == (14, 1)
        with factory.begin() as session:
            assert seed_demo_devices(session) == (0, 15)

        with factory() as session:
            rows = session.scalars(select(DeviceRow).order_by(DeviceRow.device_id)).all()
            assert len(rows) == 15
            preserved = session.get(DeviceRow, "CUSTOM-ID")
            assert preserved is not None
            assert preserved.status == "offline"
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()
