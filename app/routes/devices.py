from fastapi import APIRouter, HTTPException, status

from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    device_service,
)

router = APIRouter()


@router.post(
    "/devices",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "A device with this ID already exists."}},
    tags=["devices"],
)
def create_device(payload: DeviceCreate) -> DeviceResponse:
    try:
        return device_service.register(payload)
    except DeviceAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Device '{exc}' already exists",
        ) from exc


@router.get("/devices", response_model=list[DeviceResponse], tags=["devices"])
def list_devices() -> list[DeviceResponse]:
    return device_service.list()


@router.get(
    "/devices/{device_id}",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found."}},
    tags=["devices"],
)
def get_device(device_id: str) -> DeviceResponse:
    try:
        return device_service.get(device_id)
    except DeviceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found") from exc


@router.patch(
    "/devices/{device_id}/status",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found."}},
    tags=["devices"],
)
def update_device_status(device_id: str, payload: StatusUpdate) -> DeviceResponse:
    try:
        return device_service.update_status(device_id, payload)
    except DeviceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found") from exc


@router.get("/alerts", response_model=list[AlertResponse], tags=["alerts"])
def list_alerts() -> list[AlertResponse]:
    return device_service.list_alerts()
