from __future__ import annotations

from datetime import timezone

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import (
    DeviceAlertCount,
    DeviceAnalyticsResponse,
    DeviceTypeAnalytics,
    LatestAlert,
)


class SQLAlchemyAnalyticsRepository:
    """Read-only aggregate queries over the existing SQLite tables."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_device_analytics(self) -> DeviceAnalyticsResponse:
        recognized_status = or_(DeviceRow.status == "online", DeviceRow.status == "offline")
        totals = self._session.execute(
            select(
                func.count(DeviceRow.device_id),
                func.coalesce(
                    func.sum(case((DeviceRow.status == "online", 1), else_=0)), 0
                ),
                func.coalesce(
                    func.sum(case((DeviceRow.status == "offline", 1), else_=0)), 0
                ),
            ).where(recognized_status)
        ).one()

        recognized_type = or_(
            DeviceRow.device_type == "router",
            DeviceRow.device_type == "switch",
            DeviceRow.device_type == "server",
        )
        grouped_rows = self._session.execute(
            select(
                DeviceRow.device_type,
                func.count(DeviceRow.device_id),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                and_(DeviceRow.status == "online", recognized_type),
                                1,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ),
                func.coalesce(
                    func.sum(case((DeviceRow.status == "offline", 1), else_=0)), 0
                ),
            )
            .where(recognized_status)
            .group_by(DeviceRow.device_type)
            .order_by(DeviceRow.device_type)
        ).all()
        devices_by_type = [
            DeviceTypeAnalytics(
                device_type=row[0],
                total_devices=row[1],
                online_devices=row[2],
                offline_devices=row[3],
            )
            for row in grouped_rows
        ]

        total_alerts = self._session.scalar(select(func.count(AlertRow.id))) or 0

        alert_counts = self._session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                func.count(AlertRow.id).label("alert_count"),
            )
            .outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .order_by(func.count(AlertRow.id).desc(), DeviceRow.device_id)
        ).all()
        alerts_by_device = [
            DeviceAlertCount(device_id=row[0], device_name=row[1], alert_count=row[2])
            for row in alert_counts
        ]

        repeated_rows = self._session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                func.count(AlertRow.id).label("alert_count"),
            )
            .join(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .having(func.count(AlertRow.id) > 1)
            .order_by(func.count(AlertRow.id).desc(), DeviceRow.device_id)
        ).all()
        repeated_alert_devices = [
            DeviceAlertCount(device_id=row[0], device_name=row[1], alert_count=row[2])
            for row in repeated_rows
        ]

        latest_alert_ids = (
            select(AlertRow.id)
            .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
            .limit(5)
            .subquery()
        )
        latest_rows = self._session.execute(
            select(
                AlertRow.id,
                AlertRow.device_id,
                DeviceRow.name,
                AlertRow.message,
                AlertRow.timestamp,
            )
            .join(latest_alert_ids, AlertRow.id == latest_alert_ids.c.id)
            .outerjoin(DeviceRow, DeviceRow.device_id == AlertRow.device_id)
            .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
        ).all()
        latest_alerts = []
        for row in latest_rows:
            timestamp = row[4]
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            latest_alerts.append(
                LatestAlert(
                    id=row[0],
                    device_id=row[1],
                    device_name=row[2],
                    message=row[3],
                    timestamp=timestamp,
                )
            )

        return DeviceAnalyticsResponse(
            total_devices=totals[0],
            online_devices=totals[1],
            offline_devices=totals[2],
            devices_by_type=devices_by_type,
            total_alerts=total_alerts,
            alerts_by_device=alerts_by_device,
            repeated_alert_devices=repeated_alert_devices,
            latest_alerts=latest_alerts,
        )
