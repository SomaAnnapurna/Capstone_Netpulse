from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.database import SessionLocal, create_schema, session_unit_of_work
from app.db.models import DeviceRow
SEED_ROWS = [
    ("Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
    ("Branch-Router-02", "router", "192.168.60.12", "offline"),
    ("Office-Router-03", "router", "192.168.60.13", "online"),
    ("Edge-Router-04", "router", "192.168.60.14", "online"),
    ("Lab-Router-05", "router", "192.168.60.15", "offline"),
    ("Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
    ("Floor-Switch-02", "switch", "10.20.60.22", "online"),
    ("Branch-Switch-03", "switch", "10.20.60.23", "offline"),
    ("Lab-Switch-04", "switch", "10.20.60.24", "online"),
    ("Access-Switch-05", "switch", "10.20.60.25", "online"),
    ("App-Server-01", "server", "172.16.60.31", "online"),
    ("Database-Server-02", "server", "172.16.60.32", "online"),
    ("Backup-Server-03", "server", "172.16.60.33", "offline"),
    ("File-Server-04", "server", "172.16.60.34", "online"),
    ("Monitoring-Server-05", "server", "172.16.60.35", "online"),
]
_ID_PREFIX = {"router": "RTR", "switch": "SW", "server": "SRV"}


def seed_demo_devices(session: Session) -> tuple[int, int]:
    """Insert missing demo rows without changing any existing device."""
    counters: defaultdict[str, int] = defaultdict(int)
    inserted = 0
    skipped = 0
    for name, device_type, ip_address, status in SEED_ROWS:
        counters[device_type] += 1
        device_id = "DEMO-{}-{:03d}".format(
            _ID_PREFIX[device_type], counters[device_type]
        )
        existing = session.scalar(
            select(DeviceRow).where(
                or_(
                    DeviceRow.name == name,
                    DeviceRow.ip_address == ip_address,
                    DeviceRow.device_id == device_id,
                )
            )
        )
        if existing is not None:
            skipped += 1
            continue

        session.add(
            DeviceRow(
                device_id=device_id,
                name=name,
                device_type=device_type,
                ip_address=ip_address,
                status=status,
            )
        )
        inserted += 1
    session.flush()
    return inserted, skipped


def main() -> None:
    create_schema()
    with session_unit_of_work(SessionLocal) as session:
        inserted, skipped = seed_demo_devices(session)
    print("Seed complete: inserted={}, skipped={}".format(inserted, skipped))


if __name__ == "__main__":
    main()
