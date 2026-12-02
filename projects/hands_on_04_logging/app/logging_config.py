import logging
import re
import sys
import traceback
from typing import Any

import structlog


_SAFE_DEVICE_ID = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
_SENSITIVE_FIELDS = {"password", "token", "api_key", "authorization", "secret"}
_configured = False


def safe_device_id(device_id: str) -> str:
    return device_id if _SAFE_DEVICE_ID.fullmatch(device_id) else "***"


def redact_sensitive_fields(
    logger: Any, method_name: str, event_dict: dict[str, Any]
) -> dict[str, Any]:
    for key in tuple(event_dict):
        if key.casefold() in _SENSITIVE_FIELDS:
            event_dict[key] = "***"
    return event_dict


def safe_exception_processor(
    logger: Any, method_name: str, event_dict: dict[str, Any]
) -> dict[str, Any]:
    exc_info = event_dict.pop("exc_info", None)
    if exc_info is True:
        exc_info = sys.exc_info()
    if isinstance(exc_info, tuple) and len(exc_info) == 3:
        error_type, _, tb = exc_info
        if error_type is not None:
            event_dict.setdefault("error_type", error_type.__name__)
        if tb is not None:
            event_dict["stack_trace"] = "\n".join(
                f'File "{frame.filename}", line {frame.lineno}, in {frame.name}'
                for frame in traceback.extract_tb(tb)
            )
    return event_dict


class StripExceptionDetailsFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.exc_info = None
        record.exc_text = None
        return True


def configure_logging() -> None:
    global _configured
    named_logger = logging.getLogger("netpulse")
    named_logger.setLevel(logging.INFO)
    named_logger.propagate = False
    if not any(
        isinstance(logger_filter, StripExceptionDetailsFilter)
        for logger_filter in named_logger.filters
    ):
        named_logger.addFilter(StripExceptionDetailsFilter())
    if not _configured:
        if not named_logger.handlers:
            handler = logging.StreamHandler(sys.stderr)
            handler.setFormatter(logging.Formatter("%(message)s"))
            named_logger.addHandler(handler)

        structlog.configure(
            processors=[
                structlog.contextvars.merge_contextvars,
                structlog.stdlib.add_log_level,
                structlog.processors.TimeStamper(fmt="iso", utc=True, key="timestamp"),
                safe_exception_processor,
                redact_sensitive_fields,
                structlog.processors.JSONRenderer(),
            ],
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )
        _configured = True
