from __future__ import annotations

import logging
import re

import structlog

_configured = False
_sensitive_fields = {
    "password", "hashed_password", "password_hash", "token", "access_token",
    "refresh_token", "api_key", "authorization", "secret", "jwt_secret_key",
}


def redact_sensitive_fields(
    logger: object, method_name: str, event_dict: dict[str, object]
) -> dict[str, object]:
    """Mask exact sensitive field names as a final safety net for flat events."""
    for key in tuple(event_dict):
        if key.lower() in _sensitive_fields:
            event_dict[key] = "***"
    return event_dict


def configure_logging() -> None:
    """Configure NetPulse JSON logs once without changing Uvicorn handlers."""
    global _configured
    if _configured:
        return

    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        redact_sensitive_fields,
        structlog.processors.format_exc_info,
    ]
    formatter = structlog.stdlib.ProcessorFormatter(
        processor=structlog.processors.JSONRenderer(),
        foreign_pre_chain=shared_processors,
    )

    app_logger = logging.getLogger("app")
    app_logger.setLevel(logging.INFO)
    app_logger.propagate = False
    if not any(getattr(handler, "_netpulse_json", False) for handler in app_logger.handlers):
        handler = logging.StreamHandler()
        handler.setFormatter(formatter)
        handler._netpulse_json = True  # type: ignore[attr-defined]
        app_logger.addHandler(handler)
    else:
        for handler in app_logger.handlers:
            if getattr(handler, "_netpulse_json", False):
                handler.setFormatter(formatter)

    structlog.configure(
        processors=shared_processors + [structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    _configured = True


def safe_device_id(value: object) -> str:
    """Keep client-controlled path/body values safe for a single log field."""
    device_id = str(value)
    if len(device_id) <= 100 and re.fullmatch(r"[A-Za-z0-9_-]+", device_id):
        return device_id
    return "***"
