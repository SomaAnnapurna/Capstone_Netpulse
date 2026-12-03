from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.routes.devices import router as devices_router
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
)

app = FastAPI(title="Netpulse Device API", version="0.1.0")
app.include_router(devices_router)


@app.on_event("startup")
def create_database_tables() -> None:
    from app.db.database import create_schema

    create_schema()


@app.exception_handler(DeviceAlreadyExistsError)
async def device_already_exists_handler(
    request: Request, exc: DeviceAlreadyExistsError
) -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content={"detail": "Device '{}' already exists".format(exc)},
    )


@app.exception_handler(DeviceNotFoundError)
async def device_not_found_handler(
    request: Request, exc: DeviceNotFoundError
) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={"detail": "Device '{}' not found".format(exc)},
    )


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
