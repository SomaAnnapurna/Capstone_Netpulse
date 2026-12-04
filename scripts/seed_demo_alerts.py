from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.db.database import SessionLocal, session_unit_of_work
from app.db.models import AlertRow, DeviceRow


DEMO_ALERTS = (
    (
        "DEMO-HO7-ALERT-01",
        "RTR-301",
        "Simulated interface flap detected; monitoring for recovery.",
        datetime(2026, 12, 4, 10, 0, tzinfo=timezone.utc),
    ),
    (
        "DEMO-HO7-ALERT-02",
        "RTR-301",
        "Simulated interface flap detected again; repeated alert for analytics practice.",
        datetime(2026, 12, 4, 10, 5, tzinfo=timezone.utc),
    ),
    (
        "DEMO-HO7-ALERT-03",
        "DEMO-RTR-002",
        "Simulated WAN link unavailable; inspect the branch router.",
        datetime(2026, 12, 4, 10, 10, tzinfo=timezone.utc),
    ),
    (
        "DEMO-HO7-ALERT-04",
        "DEMO-SW-003",
        "Simulated switch uplink interruption; verify the branch connection.",
        datetime(2026, 12, 4, 10, 15, tzinfo=timezone.utc),
    ),
)
DEMO_PREFIX = "DEMO-HO7-ALERT-"


def seed_demo_alerts(session_factory=SessionLocal) -> tuple[int, int]:
    """Add only missing Hands-on 7 demo alerts; never modify existing rows."""
    inserted = skipped = 0
    with session_unit_of_work(session_factory) as session:
        device_ids = {row[0] for row in session.execute(select(DeviceRow.device_id))}
        missing = sorted({device_id for _, device_id, _, _ in DEMO_ALERTS} - device_ids)
        if missing:
            raise RuntimeError("Demo alert devices are missing: {}".format(", ".join(missing)))

        existing_messages = set(
            session.scalars(
                select(AlertRow.message).where(AlertRow.message.like(DEMO_PREFIX + "%"))
            ).all()
        )
        for marker, device_id, description, timestamp in DEMO_ALERTS:
            message = "{}: {}".format(marker, description)
            if message in existing_messages:
                skipped += 1
                continue
            session.add(
                AlertRow(
                    device_id=device_id,
                    message=message,
                    timestamp=timestamp,
                )
            )
            inserted += 1
        session.flush()
    return inserted, skipped


def main() -> None:
    inserted, skipped = seed_demo_alerts()
    print("Demo alert seed complete: inserted={}, skipped={}".format(inserted, skipped))


if __name__ == "__main__":
    main()
