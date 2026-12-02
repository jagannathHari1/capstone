import asyncio
from datetime import datetime, timezone

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.db.database import session_dependency
from app.db.models import AlertRow
from app.models import AlertResponse, DeviceCreate
from app.repositories.contracts import DeviceRepository
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)
from app.services.probe import simulate_device_probe


def create_service(session: Session) -> DeviceService:
    return DeviceService(SQLAlchemyDeviceRepository(session))


def make_device(
    device_id: str = "RTR-101",
    device_type: str = "router",
    status: str = "online",
) -> DeviceCreate:
    return DeviceCreate(
        device_id=device_id,
        name="Branch Router",
        device_type=device_type,
        ip_address="192.168.10.1",
        status=status,
    )


def test_create_read_update_and_list(db_session: Session) -> None:
    service = create_service(db_session)
    registered = service.register(make_device())
    db_session.commit()

    assert service.get_device("RTR-101") == registered
    assert service.list() == [registered]
    updated = service.update_status("RTR-101", "offline")
    db_session.commit()
    assert updated.status == "offline"
    assert service.get_device("RTR-101").status == "offline"


def test_duplicate_registration_raises_domain_error(db_session: Session) -> None:
    service = create_service(db_session)
    service.register(make_device())
    db_session.commit()

    with pytest.raises(DeviceAlreadyExistsError):
        service.register(make_device())


def test_missing_device_raises_domain_error(db_session: Session) -> None:
    with pytest.raises(DeviceNotFoundError):
        create_service(db_session).get_device("missing")


def test_initial_offline_registration_does_not_create_alert(db_session: Session) -> None:
    service = create_service(db_session)
    service.register(make_device(status="offline"))
    db_session.commit()
    assert service.list_alerts() == []


def test_online_to_offline_and_repeated_offline_create_one_alert(
    db_session: Session,
) -> None:
    service = create_service(db_session)
    service.register(make_device())
    db_session.commit()

    service.update_status("RTR-101", "offline")
    service.update_status("RTR-101", "offline")
    db_session.commit()

    alerts = service.list_alerts()
    assert len(alerts) == 1
    assert alerts[0].device_id == "RTR-101"
    assert alerts[0].timestamp.tzinfo is not None
    assert service.get_device("RTR-101").status == "offline"


def test_empty_summary(db_session: Session) -> None:
    assert create_service(db_session).get_device_summary().model_dump() == {
        "total_devices": 0,
        "online_count": 0,
        "offline_count": 0,
        "device_types": [],
    }


def test_populated_summary_has_counts_and_sorted_unique_types(
    db_session: Session,
) -> None:
    service = create_service(db_session)
    service.register(make_device())
    service.register(make_device("SW-102", "switch"))
    service.register(make_device("SW-103", "switch"))
    service.update_status("RTR-101", "offline")

    summary = service.get_device_summary()

    assert summary.total_devices == 3
    assert summary.online_count == 2
    assert summary.offline_count == 1
    assert summary.device_types == ["router", "switch"]


def test_probe_is_simulated_and_deterministic() -> None:
    result = asyncio.run(simulate_device_probe("RTR-101"))
    assert result == {
        "device_id": "RTR-101",
        "reachable": True,
        "simulated": True,
    }


def test_repository_satisfies_device_protocol(db_session: Session) -> None:
    assert isinstance(SQLAlchemyDeviceRepository(db_session), DeviceRepository)


@pytest.mark.parametrize("device_type", ["router", "switch", "server"])
@pytest.mark.parametrize("device_status", ["online", "offline"])
def test_all_supported_type_and_status_combinations(
    db_session: Session, device_type: str, device_status: str
) -> None:
    service = create_service(db_session)
    registered = service.register(
        make_device(
            device_id=f"{device_type}-{device_status}",
            device_type=device_type,
            status=device_status,
        )
    )
    assert registered.device_type == device_type
    assert registered.status == device_status
    assert service.list_alerts() == []


def test_persistence_across_separate_sessions(
    session_factory: sessionmaker[Session],
) -> None:
    with session_factory() as session:
        create_service(session).register(make_device())
        session.commit()

    with session_factory() as session:
        assert create_service(session).get_device("RTR-101").name == "Branch Router"


def test_failed_unit_of_work_rolls_back_status_and_alert_atomically(
    session_factory: sessionmaker[Session],
) -> None:
    with session_factory() as session:
        create_service(session).register(make_device())
        session.commit()

    unit_of_work = session_dependency(session_factory)
    transaction_session = next(unit_of_work)
    service = create_service(transaction_session)
    service.update_status("RTR-101", "offline")
    transaction_session.flush()

    with pytest.raises(RuntimeError, match="forced rollback"):
        unit_of_work.throw(RuntimeError("forced rollback"))

    with session_factory() as verification_session:
        repository = SQLAlchemyDeviceRepository(verification_session)
        assert repository.get_device("RTR-101").status == "online"
        assert repository.list_alerts() == []


def test_stored_orm_rows_match_public_alert_fields(db_session: Session) -> None:
    row = AlertRow(
        device_id="RTR-101",
        message="offline",
        timestamp=datetime.now(timezone.utc),
    )
    db_session.add(row)
    db_session.flush()
    assert SQLAlchemyDeviceRepository(db_session).list_alerts() == [
        AlertResponse(
            device_id="RTR-101",
            message="offline",
            timestamp=row.timestamp.replace(tzinfo=timezone.utc),
        )
    ]
