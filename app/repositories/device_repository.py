from __future__ import annotations

from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceType,
    StatusUpdate,
)
from app.repositories.contracts import DeviceRepository


class InMemoryDeviceRepository(DeviceRepository):
    """Own process-local device and alert collections, reset on restart."""

    def __init__(self) -> None:
        self._devices: dict[str, DeviceResponse] = {}
        self._alerts: list[AlertResponse] = []

    def add_device(self, payload: DeviceCreate) -> DeviceResponse:
        device = DeviceResponse(**payload.model_dump())
        self._devices[device.device_id] = device.model_copy(deep=True)
        return device.model_copy(deep=True)

    def list_devices(
        self,
        status: DeviceStatus | None = None,
        device_type: DeviceType | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[DeviceResponse]:
        devices = sorted(self._devices.values(), key=lambda device: device.device_id)
        if status is not None:
            devices = [device for device in devices if device.status == status]
        if device_type is not None:
            devices = [device for device in devices if device.device_type == device_type]
        if search:
            term = search.casefold()
            devices = [
                device for device in devices
                if term in " ".join(
                    [device.device_id, device.name, device.device_type, device.ip_address]
                ).casefold()
            ]
        if offset:
            devices = devices[offset:]
        if limit is not None:
            devices = devices[:limit]
        return [device.model_copy(deep=True) for device in devices]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        device = self._devices.get(device_id)
        return device.model_copy(deep=True) if device is not None else None

    def update_status(
        self, device_id: str, payload: StatusUpdate
    ) -> DeviceResponse | None:
        current = self._devices.get(device_id)
        if current is None:
            return None
        updated = current.model_copy(update=payload.model_dump(), deep=True)
        self._devices[device_id] = updated.model_copy(deep=True)
        return updated.model_copy(deep=True)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        stored_alert = alert.model_copy(deep=True)
        self._alerts.append(stored_alert)
        return stored_alert.model_copy(deep=True)

    def list_alerts(self) -> list[AlertResponse]:
        return [alert.model_copy(deep=True) for alert in self._alerts]
