from __future__ import annotations

from fastapi import APIRouter, status

from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceSummary,
    ProbeResponse,
    StatusUpdate,
)
from app.services.probe import simulate_device_probe
from app.services.device_service import device_service

router = APIRouter()


@router.post(
    "/devices",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "A device with this ID already exists."}},
    tags=["devices"],
)
def create_device(payload: DeviceCreate) -> DeviceResponse:
    return device_service.register(payload)


@router.get("/devices", response_model=list[DeviceResponse], tags=["devices"])
def list_devices() -> list[DeviceResponse]:
    return device_service.list()


@router.get("/devices/summary", response_model=DeviceSummary, tags=["devices"])
def get_device_summary() -> DeviceSummary:
    return device_service.get_device_summary()


@router.get(
    "/devices/{device_id}/probe",
    response_model=ProbeResponse,
    tags=["devices"],
)
async def probe_device(device_id: str) -> dict[str, str | bool]:
    device_service.get(device_id)
    return await simulate_device_probe(device_id)


@router.get(
    "/devices/{device_id}",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found."}},
    tags=["devices"],
)
def get_device(device_id: str) -> DeviceResponse:
    return device_service.get(device_id)


@router.patch(
    "/devices/{device_id}/status",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found."}},
    tags=["devices"],
)
def update_device_status(device_id: str, payload: StatusUpdate) -> DeviceResponse:
    return device_service.update_status(device_id, payload)


@router.get("/alerts", response_model=list[AlertResponse], tags=["alerts"])
def list_alerts() -> list[AlertResponse]:
    return device_service.list_alerts()
