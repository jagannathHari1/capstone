from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .repositories.device_repository import InMemoryDeviceRepository
from .routes.devices import create_devices_router
from .services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)

repository = InMemoryDeviceRepository()
service = DeviceService(repository)

app = FastAPI(title="NetPulse Network Monitoring API")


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


register_exception_handlers(app)
app.include_router(create_devices_router(service))
