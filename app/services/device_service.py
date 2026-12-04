from __future__ import annotations

import structlog

from app.events import create_offline_alert
from app.logging_config import safe_device_id
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceSummary,
    DeviceType,
    StatusUpdate,
)
from app.repositories.contracts import DeviceRepository

logger = structlog.get_logger(__name__)


class DeviceAlreadyExistsError(Exception):
    """Raised when registering a device ID that is already in use."""


class DeviceNotFoundError(Exception):
    """Raised when an operation refers to an unknown device ID."""


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self._repository = repository

    def register(self, payload: DeviceCreate) -> DeviceResponse:
        if self._repository.get_device(payload.device_id) is not None:
            raise DeviceAlreadyExistsError(payload.device_id)
        device = self._repository.add_device(payload)
        logger.info("device_registered", device_id=safe_device_id(device.device_id))
        return device

    def list(
        self,
        status: DeviceStatus | None = None,
        device_type: DeviceType | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[DeviceResponse]:
        return self._repository.list_devices(
            status=status,
            device_type=device_type,
            search=search,
            limit=limit,
            offset=offset,
        )

    def get_device_summary(self) -> DeviceSummary:
        devices = self._repository.list_devices()
        counts = {"online": 0, "offline": 0}
        device_types = set()

        for device in devices:
            counts[device.status] += 1
            device_types.add(device.device_type)

        return DeviceSummary(
            total_devices=len(devices),
            online_count=counts["online"],
            offline_count=counts["offline"],
            device_types=sorted(device_types),
        )

    def get(self, device_id: str) -> DeviceResponse:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def update_status(self, device_id: str, payload: StatusUpdate) -> DeviceResponse:
        current = self._repository.get_device(device_id)
        if current is None:
            raise DeviceNotFoundError(device_id)

        updated = self._repository.update_status(device_id, payload)
        if updated is None:
            raise DeviceNotFoundError(device_id)

        if current.status == "online" and updated.status == "offline":
            create_offline_alert(self._repository, device_id)
        logger.info(
            "device_status_changed",
            device_id=safe_device_id(device_id),
            previous_status=current.status,
            status=updated.status,
        )
        return updated

    def list_alerts(self) -> list[AlertResponse]:
        return self._repository.list_alerts()


