from __future__ import annotations

from pathlib import Path
import argparse
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete, func, select

from app.db.database import SessionLocal, session_unit_of_work
from app.db.models import AlertRow


DEMO_PREFIX = "DEMO-HO7-ALERT-%"


def cleanup_demo_alerts(apply: bool = False, session_factory=SessionLocal) -> int:
    """Count or delete only alerts carrying the unique Hands-on 7 marker."""
    with session_unit_of_work(session_factory) as session:
        count = session.scalar(
            select(func.count(AlertRow.id)).where(AlertRow.message.like(DEMO_PREFIX))
        ) or 0
        if apply:
            session.execute(delete(AlertRow).where(AlertRow.message.like(DEMO_PREFIX)))
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="delete only DEMO-HO7-ALERT-* rows (the default is a count-only preview)",
    )
    args = parser.parse_args()
    count = cleanup_demo_alerts(apply=args.apply)
    verb = "Deleted" if args.apply else "Would delete"
    print("{} {} marked demo alerts.".format(verb, count))


if __name__ == "__main__":
    main()
