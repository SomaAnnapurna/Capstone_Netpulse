from __future__ import annotations

import structlog
from typing import Optional

from fastapi import APIRouter, Depends, Query, status

from app.auth import get_current_user, require_admin
from app.db.models import UserRow
from app.dependencies import get_device_service
from app.logging_config import safe_device_id
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceSummary,
    DeviceType,
    ProbeResponse,
    StatusUpdate,
)
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe
from app.settings import DEFAULT_PAGE_SIZE

router = APIRouter()
logger = structlog.get_logger(__name__)


@router.post(
    "/devices",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "A device with this ID already exists."}},
    tags=["devices"],
)
def create_device(
    payload: DeviceCreate,
    _admin: UserRow = Depends(require_admin),
    device_service: DeviceService = Depends(get_device_service, scope="function"),
) -> DeviceResponse:
    logger.info("device_registration_requested", device_id=safe_device_id(payload.device_id))
    return device_service.register(payload)


@router.get("/devices", response_model=list[DeviceResponse], tags=["devices"])
def list_devices(
    status_filter: Optional[DeviceStatus] = Query(default=None, alias="status"),
    device_type: Optional[DeviceType] = None,
    search: Optional[str] = None,
    limit: Optional[int] = Query(default=None, ge=1, le=100),
    offset: Optional[int] = Query(default=None, ge=0),
    _user: UserRow = Depends(get_current_user),
    device_service: DeviceService = Depends(get_device_service, scope="function"),
) -> list[DeviceResponse]:
    effective_limit = limit
    effective_offset = offset or 0
    if effective_limit is None and offset is not None:
        effective_limit = DEFAULT_PAGE_SIZE
    return device_service.list(
        status=status_filter,
        device_type=device_type,
        search=search,
        limit=effective_limit,
        offset=effective_offset,
    )


@router.get("/devices/summary", response_model=DeviceSummary, tags=["devices"])
def get_device_summary(
    _user: UserRow = Depends(get_current_user),
    device_service: DeviceService = Depends(get_device_service, scope="function"),
) -> DeviceSummary:
    return device_service.get_device_summary()


@router.get(
    "/devices/{device_id}/probe",
    response_model=ProbeResponse,
    tags=["devices"],
)
async def probe_device(
    device_id: str,
    _user: UserRow = Depends(get_current_user),
    device_service: DeviceService = Depends(get_device_service, scope="function"),
) -> dict[str, str | bool]:
    device_service.get(device_id)
    return await simulate_device_probe(device_id)


@router.get(
    "/devices/{device_id}",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found."}},
    tags=["devices"],
)
def get_device(
    device_id: str,
    _user: UserRow = Depends(get_current_user),
    device_service: DeviceService = Depends(get_device_service, scope="function"),
) -> DeviceResponse:
    return device_service.get(device_id)


@router.patch(
    "/devices/{device_id}/status",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found."}},
    tags=["devices"],
)
def update_device_status(
    device_id: str,
    payload: StatusUpdate,
    _admin: UserRow = Depends(require_admin),
    device_service: DeviceService = Depends(get_device_service, scope="function"),
) -> DeviceResponse:
    return device_service.update_status(device_id, payload)


@router.get("/alerts", response_model=list[AlertResponse], tags=["alerts"])
def list_alerts(
    _user: UserRow = Depends(get_current_user),
    device_service: DeviceService = Depends(get_device_service, scope="function"),
) -> list[AlertResponse]:
    return device_service.list_alerts()
