import time
import uuid
from contextlib import asynccontextmanager
from typing import AsyncIterator

import structlog
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse
from starlette.responses import Response

from app.logging_config import configure_logging, safe_device_id
from app.routes.analytics import router as analytics_router
from app.routes.auth import router as auth_router
from app.routes.devices import router as devices_router
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
)
from app.settings import CORS_ORIGINS

@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    from app.db.database import create_schema

    create_schema()
    yield


app = FastAPI(title="Netpulse Device API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(CORS_ORIGINS),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)
app.include_router(devices_router)
app.include_router(analytics_router)
app.include_router(auth_router)
logger = structlog.get_logger("app.request")


@app.exception_handler(RequestValidationError)
async def request_validation_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    errors = []
    for error in exc.errors():
        safe_error = dict(error)
        location = error.get("loc", ())
        if any(str(part).lower() == "password" for part in location):
            safe_error.pop("input", None)
        errors.append(safe_error)
    return JSONResponse(status_code=422, content=jsonable_encoder({"detail": errors}))


@app.exception_handler(DeviceAlreadyExistsError)
async def device_already_exists_handler(
    request: Request, exc: DeviceAlreadyExistsError
) -> JSONResponse:
    logger.warning(
        "device_already_exists",
        error_type=type(exc).__name__,
        device_id=safe_device_id(exc),
    )
    return JSONResponse(
        status_code=409,
        content={"detail": "Device '{}' already exists".format(exc)},
    )


@app.exception_handler(DeviceNotFoundError)
async def device_not_found_handler(
    request: Request, exc: DeviceNotFoundError
) -> JSONResponse:
    logger.warning(
        "device_not_found",
        error_type=type(exc).__name__,
        device_id=safe_device_id(exc),
    )
    return JSONResponse(
        status_code=404,
        content={"detail": "Device '{}' not found".format(exc)},
    )


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception) -> PlainTextResponse:
    # The middleware records the stack trace; keep the generic HTTP response safe
    # and attach the same request ID after Starlette's outer error handler runs.
    request_id = getattr(request.state, "request_id", "")
    headers = {"X-Request-ID": request_id} if request_id else {}
    return PlainTextResponse("Internal Server Error", status_code=500, headers=headers)


@app.middleware("http")
async def request_tracing_middleware(request: Request, call_next) -> Response:
    structlog.contextvars.clear_contextvars()
    supplied_id = request.headers.get("X-Request-ID", "")
    request_id = (
        supplied_id
        if len(supplied_id) <= 64 and supplied_id.isascii()
        and supplied_id.replace("_", "a").replace("-", "a").isalnum()
        else uuid.uuid4().hex
    )
    request.state.request_id = request_id
    structlog.contextvars.bind_contextvars(request_id=request_id)
    started = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response
    except Exception as exc:
        logger.exception("request_failed", error_type=type(exc).__name__)
        raise
    finally:
        route = request.scope.get("route")
        path = getattr(route, "path", request.url.path)
        logger.info(
            "request_completed",
            method=request.method,
            path=path,
            status_code=status_code,
            duration_ms=round((time.perf_counter() - started) * 1000, 3),
        )
        structlog.contextvars.clear_contextvars()


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
