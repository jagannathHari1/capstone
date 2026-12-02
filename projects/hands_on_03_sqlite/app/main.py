from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .db.database import Base, engine
from .routes.devices import create_devices_router
from .services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError


@asynccontextmanager
async def lifespan(_application: FastAPI) -> AsyncIterator[None]:
    from .db import models as _models

    Base.metadata.create_all(bind=engine)
    yield


def register_exception_handlers(application: FastAPI) -> None:
    @application.exception_handler(DeviceAlreadyExistsError)
    async def device_already_exists_handler(
        request: Request, exc: DeviceAlreadyExistsError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=409,
            content={"detail": "Device already exists"},
        )

    @application.exception_handler(DeviceNotFoundError)
    async def device_not_found_handler(
        request: Request, exc: DeviceNotFoundError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={"detail": "Device not found"},
        )


app = FastAPI(title="NetPulse Network Monitoring API", lifespan=lifespan)
register_exception_handlers(app)
app.include_router(create_devices_router())
