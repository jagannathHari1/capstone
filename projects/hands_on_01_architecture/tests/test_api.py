from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from projects.hands_on_01_architecture.app.repositories.device_repository import (
    InMemoryDeviceRepository,
)
from projects.hands_on_01_architecture.app.routes.devices import create_devices_router
from projects.hands_on_01_architecture.app.services.device_service import DeviceService


def create_client() -> TestClient:
    app = FastAPI()
    app.include_router(create_devices_router(DeviceService(InMemoryDeviceRepository())))
    return TestClient(app)


def test_all_routes_and_single_transition_alert() -> None:
    client = create_client()

    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/devices").json() == []
    assert client.get("/alerts").json() == []

    created = client.post(
        "/devices",
        json={
            "device_id": "RTR-101",
            "name": "Branch Router",
            "device_type": "router",
            "ip_address": "192.168.10.1",
            "status": "online",
        },
    )
    assert created.status_code == 201
    assert client.get("/devices/RTR-101").json()["device_id"] == "RTR-101"
    assert client.patch(
        "/devices/RTR-101/status", json={"status": "offline"}
    ).json()["status"] == "offline"
    assert client.patch(
        "/devices/RTR-101/status", json={"status": "offline"}
    ).status_code == 200
    alerts = client.get("/alerts").json()
    assert len(alerts) == 1
    assert alerts[0]["device_id"] == "RTR-101"
    assert client.post(
        "/devices",
        json={
            "device_id": "RTR-101",
            "name": "Branch Router",
            "device_type": "router",
            "ip_address": "192.168.10.1",
        },
    ).status_code == 409


def test_invalid_and_missing_inputs_return_documented_errors() -> None:
    client = create_client()
    invalid_ip = client.post(
        "/devices",
        json={
            "device_id": "RTR-102",
            "name": "Invalid Router",
            "device_type": "router",
            "ip_address": "999.1.1.1",
        },
    )
    assert invalid_ip.status_code == 422
    assert client.get("/devices/missing").status_code == 404
    assert client.patch(
        "/devices/missing/status", json={"status": "offline"}
    ).status_code == 404
    assert client.patch(
        "/devices/missing/status", json={"status": "unknown"}
    ).status_code == 422


@pytest.mark.parametrize("device_type", ["router", "switch", "server"])
@pytest.mark.parametrize("device_status", ["online", "offline"])
def test_supported_device_type_and_status_combinations(
    device_type: str, device_status: str
) -> None:
    client = create_client()
    response = client.post(
        "/devices",
        json={
            "device_id": f"{device_type}-{device_status}",
            "name": "Test Device",
            "device_type": device_type,
            "ip_address": "192.168.10.2",
            "status": device_status,
        },
    )
    assert response.status_code == 201
    assert response.json()["device_type"] == device_type
    assert response.json()["status"] == device_status


def test_omitted_status_defaults_to_online() -> None:
    response = create_client().post(
        "/devices",
        json={
            "device_id": "RTR-DEFAULT",
            "name": "Default Status Router",
            "device_type": "router",
            "ip_address": "192.168.10.3",
        },
    )
    assert response.status_code == 201
    assert response.json()["status"] == "online"
