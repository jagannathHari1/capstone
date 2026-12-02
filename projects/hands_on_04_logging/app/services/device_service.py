from __future__ import annotations

import structlog

from ..events import create_offline_alert
from ..logging_config import safe_device_id
from ..models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceSummary,
)
from ..repositories.contracts import DeviceRepository


class DeviceAlreadyExistsError(Exception):
    def __init__(self, device_id: str) -> None:
        self.device_id = device_id
        super().__init__(device_id)


class DeviceNotFoundError(Exception):
    def __init__(self, device_id: str) -> None:
        self.device_id = device_id
        super().__init__(device_id)


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self.repository = repository

    def register(self, device: DeviceCreate) -> DeviceResponse:
        if self.repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(device.device_id)
        registered = self.repository.add_device(DeviceResponse.model_validate(device))
        structlog.get_logger("netpulse").info(
            "device_registered",
            device_id=safe_device_id(device.device_id),
        )
        return registered

    def list(self) -> list[DeviceResponse]:
        return self.repository.list_devices()

    def get(self, device_id: str) -> DeviceResponse:
        return self.get_device(device_id)

    def get_device(self, device_id: str) -> DeviceResponse:
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def get_device_summary(self) -> DeviceSummary:
        devices = self.repository.list_devices()
        counts = {
            "online": sum(device.status == "online" for device in devices),
            "offline": sum(device.status == "offline" for device in devices),
        }
        device_types = {device.device_type for device in devices}
        return DeviceSummary(
            total_devices=len(devices),
            online_count=counts["online"],
            offline_count=counts["offline"],
            device_types=sorted(device_types),
        )

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        existing = self.repository.get_device(device_id)
        if existing is None:
            raise DeviceNotFoundError(device_id)
        updated = self.repository.update_status(device_id, status)
        if updated is None:
            raise DeviceNotFoundError(device_id)
        if existing.status != status:
            structlog.get_logger("netpulse").info(
                "device_status_changed",
                device_id=safe_device_id(device_id),
                old_status=existing.status,
                new_status=status,
            )
        if existing.status == "online" and status == "offline":
            create_offline_alert(self.repository, device_id)
        return updated

    def list_alerts(self) -> list[AlertResponse]:
        return self.repository.list_alerts()
