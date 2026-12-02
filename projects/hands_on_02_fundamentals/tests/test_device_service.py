import asyncio

import pytest

from app.models import DeviceCreate
from app.repositories.contracts import DeviceRepository
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)
from app.services.probe import simulate_device_probe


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


def test_empty_summary() -> None:
    summary = make_service().get_device_summary()
    assert summary.model_dump() == {
        "total_devices": 0,
        "online_count": 0,
        "offline_count": 0,
        "device_types": [],
    }


def test_populated_summary_has_counts_and_sorted_unique_types() -> None:
    service = make_service()
    service.register(make_device())
    service.register(
        DeviceCreate(
            device_id="SW-102",
            name="Floor Switch",
            device_type="switch",
            ip_address="192.168.10.2",
        )
    )
    service.register(
        DeviceCreate(
            device_id="SW-103",
            name="Second Switch",
            device_type="switch",
            ip_address="192.168.10.3",
        )
    )
    service.update_status("RTR-101", "offline")

    summary = service.get_device_summary()

    assert summary.total_devices == 3
    assert summary.online_count == 2
    assert summary.offline_count == 1
    assert summary.device_types == ["router", "switch"]


def test_simulated_probe_returns_deterministic_result() -> None:
    result = asyncio.run(simulate_device_probe("RTR-101"))
    assert result == {
        "device_id": "RTR-101",
        "reachable": True,
        "simulated": True,
    }


def test_in_memory_repository_satisfies_device_protocol() -> None:
    assert isinstance(InMemoryDeviceRepository(), DeviceRepository)


@pytest.mark.parametrize("device_type", ["router", "switch", "server"])
@pytest.mark.parametrize("device_status", ["online", "offline"])
def test_all_supported_device_type_and_status_combinations(
    device_type: str, device_status: str
) -> None:
    service = make_service()
    device = DeviceCreate(
        device_id=f"{device_type}-{device_status}",
        name="Test Device",
        device_type=device_type,
        ip_address="192.168.10.4",
        status=device_status,
    )

    registered = service.register(device)

    assert registered.device_type == device_type
    assert registered.status == device_status
    assert service.list_alerts() == []
