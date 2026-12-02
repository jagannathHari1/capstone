from copy import deepcopy

from ..models import AlertResponse, DeviceResponse, DeviceStatus


class InMemoryDeviceRepository:
    def __init__(self) -> None:
        self._devices: dict[str, DeviceResponse] = {}
        self._alerts: list[AlertResponse] = []

    def add_device(self, device: DeviceResponse) -> DeviceResponse:
        self._devices[device.device_id] = deepcopy(device)
        return deepcopy(device)

    def list_devices(self) -> list[DeviceResponse]:
        return deepcopy(list(self._devices.values()))

    def get_device(self, device_id: str) -> DeviceResponse | None:
        device = self._devices.get(device_id)
        return deepcopy(device) if device is not None else None

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse | None:
        device = self._devices.get(device_id)
        if device is None:
            return None
        device.status = status
        return deepcopy(device)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        self._alerts.append(deepcopy(alert))
        return deepcopy(alert)

    def list_alerts(self) -> list[AlertResponse]:
        return deepcopy(self._alerts)
