import re
import time
import uuid

import structlog
from fastapi import Request
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response


_SAFE_REQUEST_ID = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
logger = structlog.get_logger("netpulse")


def resolve_request_id(client_value: str | None) -> str:
    if client_value is not None and _SAFE_REQUEST_ID.fullmatch(client_value):
        return client_value
    return uuid.uuid4().hex


async def request_id_middleware(
    request: Request, call_next: RequestResponseEndpoint
) -> Response:
    structlog.contextvars.clear_contextvars()
    request_id = resolve_request_id(request.headers.get("X-Request-ID"))
    request.state.request_id = request_id
    structlog.contextvars.bind_contextvars(request_id=request_id)
    started_at = time.perf_counter()
    status_code = 500

    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    except Exception as exc:
        logger.exception("request_failed", error_type=type(exc).__name__)
        raise
    finally:
        route = request.scope.get("route")
        path = getattr(route, "path", request.url.path)
        duration_ms = (time.perf_counter() - started_at) * 1000
        logger.info(
            "request_completed",
            method=request.method,
            path=path,
            status_code=status_code,
            duration_ms=round(duration_ms, 3),
        )
        structlog.contextvars.clear_contextvars()
