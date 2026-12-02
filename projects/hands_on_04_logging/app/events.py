from datetime import datetime, timezone

import structlog

from .logging_config import safe_device_id
from .models import AlertResponse
from .repositories.contracts import DeviceRepository


def create_offline_alert(repository: DeviceRepository, device_id: str) -> AlertResponse:
    alert = AlertResponse(
        device_id=device_id,
        message=f"Device {device_id} changed from online to offline.",
        timestamp=datetime.now(timezone.utc),
    )
    saved_alert = repository.save_alert(alert)
    structlog.get_logger("netpulse").info(
        "offline_alert_created",
        device_id=safe_device_id(device_id),
    )
    return saved_alert
