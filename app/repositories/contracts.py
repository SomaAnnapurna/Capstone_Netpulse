from __future__ import annotations

from typing import Protocol

from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate


class DeviceRepository(Protocol):
    """Storage operations required by the device service and alert handling."""

    def add_device(self, payload: DeviceCreate) -> DeviceResponse: ...

    def list_devices(self) -> list[DeviceResponse]: ...

    def get_device(self, device_id: str) -> DeviceResponse | None: ...

    def update_status(
        self, device_id: str, payload: StatusUpdate
    ) -> DeviceResponse | None: ...

    def save_alert(self, alert: AlertResponse) -> AlertResponse: ...

    def list_alerts(self) -> list[AlertResponse]: ...
