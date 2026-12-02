import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.models import DeviceResponse
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from scripts.seed_devices import DEMO_DEVICES, seed_devices


def register_device(
    client: TestClient,
    device_id: str,
    name: str,
    device_type: str,
    ip_address: str,
    status: str = "online",
) -> None:
    response = client.post(
        "/devices",
        json={
            "device_id": device_id,
            "name": name,
            "device_type": device_type,
            "ip_address": ip_address,
            "status": status,
        },
    )
    assert response.status_code == 201


def seed_temporary_database(session_factory: sessionmaker[Session]) -> None:
    with session_factory() as session:
        assert seed_devices(session) == (15, 0)


def test_unfiltered_list_is_sorted_and_returns_all_matches(
    client: TestClient,
) -> None:
    register_device(client, "RTR-900", "Later", "router", "192.168.90.3")
    register_device(client, "RTR-100", "Earlier", "router", "192.168.90.1")
    register_device(client, "RTR-500", "Middle", "switch", "192.168.90.2")

    response = client.get("/devices")

    assert response.status_code == 200
    assert [device["device_id"] for device in response.json()] == [
        "RTR-100",
        "RTR-500",
        "RTR-900",
    ]


def test_status_type_and_case_insensitive_search_filters_combine(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    seed_temporary_database(session_factory)

    offline_routers = client.get(
        "/devices",
        params={
            "status": "offline",
            "device_type": "router",
            "search": "rOuTeR",
        },
    )
    assert [device["name"] for device in offline_routers.json()] == [
        "Branch-Router-02",
        "Lab-Router-05",
    ]

    cisco_devices = client.get("/devices", params={"search": "cIsCo"})
    assert [device["name"] for device in cisco_devices.json()] == [
        "Cisco-Core-Router-01",
        "Cisco-Edge-Switch-01",
    ]

    servers = client.get("/devices", params={"device_type": "server"})
    assert len(servers.json()) == 5


def test_explicit_and_offset_only_pagination(client: TestClient) -> None:
    for index in range(1, 16):
        device_id = f"H5-DEMO-{index:03d}"
        register_device(
            client,
            device_id,
            f"Demo-{index:02d}",
            "router",
            f"192.168.61.{index}",
        )

    all_devices = client.get("/devices")
    explicit_page = client.get("/devices", params={"limit": 5, "offset": 5})
    limit_only = client.get("/devices", params={"limit": 5})
    offset_only = client.get("/devices", params={"offset": 5})

    assert len(all_devices.json()) == 15
    assert [device["device_id"] for device in explicit_page.json()] == [
        f"H5-DEMO-{index:03d}" for index in range(6, 11)
    ]
    assert [device["device_id"] for device in limit_only.json()] == [
        f"H5-DEMO-{index:03d}" for index in range(1, 6)
    ]
    assert [device["device_id"] for device in offset_only.json()] == [
        f"H5-DEMO-{index:03d}" for index in range(6, 16)
    ]


@pytest.mark.parametrize(
    "query",
    [
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
        {"status": "unknown"},
        {"device_type": "firewall"},
    ],
)
def test_invalid_filters_and_pagination_return_422(
    client: TestClient, query: dict[str, int | str]
) -> None:
    assert client.get("/devices", params=query).status_code == 422


def test_seed_is_idempotent_and_preserves_unrelated_devices(
    db_session: Session,
) -> None:
    repository = SQLAlchemyDeviceRepository(db_session)
    original = DeviceResponse(
        device_id="H5-DEMO-001",
        name="Existing Gateway",
        device_type="router",
        ip_address="192.168.99.1",
        status="online",
    )
    repository.add_device(original)
    db_session.commit()

    assert seed_devices(db_session) == (15, 0)
    assert seed_devices(db_session) == (0, 15)

    devices = repository.list_devices()
    assert len(devices) == 16
    assert repository.get_device("H5-DEMO-001") == original
    assert repository.get_device("H5-DEMO-001-2").name == "Cisco-Core-Router-01"
    assert {
        device.name for device in devices if device.name != "Existing Gateway"
    } == {seed.name for seed in DEMO_DEVICES}
