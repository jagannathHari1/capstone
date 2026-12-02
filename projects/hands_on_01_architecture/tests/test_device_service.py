import pytest

from projects.hands_on_01_architecture.app.models import DeviceCreate
from projects.hands_on_01_architecture.app.repositories.device_repository import (
    InMemoryDeviceRepository,
)
from projects.hands_on_01_architecture.app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


def make_service() -> DeviceService:
    return DeviceService(InMemoryDeviceRepository())


def make_device(status: str = "online") -> DeviceCreate:
    return DeviceCreate(
        device_id="RTR-101",
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
        status=status,
    )


def test_register_and_list_device() -> None:
    service = make_service()
    registered = service.register(make_device())
    assert registered.device_id == "RTR-101"
    assert service.list() == [registered]


def test_duplicate_registration_raises_domain_error() -> None:
    service = make_service()
    service.register(make_device())
    with pytest.raises(DeviceAlreadyExistsError):
        service.register(make_device())


def test_missing_device_raises_domain_error() -> None:
    with pytest.raises(DeviceNotFoundError):
        make_service().get("missing")


def test_initial_offline_registration_does_not_create_alert() -> None:
    service = make_service()
    service.register(make_device("offline"))
    assert service.list_alerts() == []


def test_online_to_offline_creates_one_alert() -> None:
    service = make_service()
    service.register(make_device())

    updated = service.update_status("RTR-101", "offline")

    assert updated.status == "offline"
    alerts = service.list_alerts()
    assert len(alerts) == 1
    assert alerts[0].device_id == "RTR-101"
    assert alerts[0].timestamp.tzinfo is not None


def test_repeated_offline_update_does_not_create_another_alert() -> None:
    service = make_service()
    service.register(make_device())
    service.update_status("RTR-101", "offline")
    service.update_status("RTR-101", "offline")
    assert len(service.list_alerts()) == 1
