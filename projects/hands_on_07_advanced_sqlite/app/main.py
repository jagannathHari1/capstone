from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import structlog
from fastapi import FastAPI, Request
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse, PlainTextResponse

from .db.database import Base, engine
from .logging_config import configure_logging, safe_device_id
from .middleware.request_id import request_id_middleware
from .routes.devices import create_devices_router
from .services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError


logger = structlog.get_logger("netpulse")


@asynccontextmanager
async def lifespan(_application: FastAPI) -> AsyncIterator[None]:
    from .db import models as _models

    configure_logging()
    Base.metadata.create_all(bind=engine)
    for index in _models.AlertRow.__table__.indexes:
        index.create(bind=engine, checkfirst=True)
    yield


def register_exception_handlers(application: FastAPI) -> None:
    @application.exception_handler(DeviceAlreadyExistsError)
    async def device_already_exists_handler(
        request: Request, exc: DeviceAlreadyExistsError
    ) -> JSONResponse:
        logger.warning(
            "device_already_exists",
            error_type=type(exc).__name__,
            device_id=safe_device_id(exc.device_id),
        )
        return JSONResponse(
            status_code=409,
            content={"detail": "Device already exists"},
        )

    @application.exception_handler(DeviceNotFoundError)
    async def device_not_found_handler(
        request: Request, exc: DeviceNotFoundError
    ) -> JSONResponse:
        logger.warning(
            "device_not_found",
            error_type=type(exc).__name__,
            device_id=safe_device_id(exc.device_id),
        )
        return JSONResponse(
            status_code=404,
            content={"detail": "Device not found"},
        )

    @application.exception_handler(Exception)
    async def unexpected_exception_handler(
        request: Request, exc: Exception
    ) -> PlainTextResponse:
        return PlainTextResponse(
            "Internal Server Error",
            status_code=500,
            headers={"X-Request-ID": request.state.request_id},
        )


app = FastAPI(title="NetPulse Network Monitoring API", lifespan=lifespan)
register_exception_handlers(app)
app.middleware("http")(request_id_middleware)
app.include_router(create_devices_router())


def custom_openapi() -> dict[str, Any]:
    if app.openapi_schema is not None:
        return app.openapi_schema

    schema = get_openapi(
        title=app.title,
        version=app.version,
        routes=app.routes,
    )
    for path_item in schema["paths"].values():
        for method, operation in path_item.items():
            if method not in {
                "get",
                "post",
                "put",
                "patch",
                "delete",
                "options",
                "head",
            }:
                continue
            operation.setdefault("parameters", []).append(
                {
                    "name": "X-Request-ID",
                    "in": "header",
                    "required": False,
                    "schema": {"type": "string"},
                    "description": (
                        "Optional trace ID. Values matching "
                        "[A-Za-z0-9_-]{1,64} are echoed; other or missing values "
                        "are replaced with a generated ID."
                    ),
                }
            )
    app.openapi_schema = schema
    return app.openapi_schema


app.openapi = custom_openapi
