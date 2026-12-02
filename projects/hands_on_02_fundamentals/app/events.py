from datetime import datetime, timezone

from .models import AlertResponse
from .repositories.contracts import DeviceRepository


def create_offline_alert(repository: DeviceRepository, device_id: str) -> AlertResponse:
    alert = AlertResponse(
        device_id=device_id,
        message=f"Device {device_id} changed from online to offline.",
        timestamp=datetime.now(timezone.utc),
    )
    return repository.save_alert(alert)
