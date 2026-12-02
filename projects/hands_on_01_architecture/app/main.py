from fastapi import FastAPI

from .repositories.device_repository import InMemoryDeviceRepository
from .routes.devices import create_devices_router
from .services.device_service import DeviceService

repository = InMemoryDeviceRepository()
service = DeviceService(repository)

app = FastAPI(title="NetPulse Network Monitoring API")
app.include_router(create_devices_router(service))
