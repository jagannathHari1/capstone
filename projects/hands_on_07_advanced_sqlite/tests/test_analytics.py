from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.repositories.analytics import SQLAlchemyDeviceAnalyticsRepository
from scripts.cleanup_demo_alerts import cleanup_demo_alerts
from scripts.seed_demo_alerts import DEMO_ALERTS, seed_demo_alerts


def add_device(
    session: Session,
    device_id: str,
    device_type: str = "router",
    status: str = "online",
) -> None:
    session.add(
        DeviceRow(
            device_id=device_id,
            name=f"{device_id} name",
            device_type=device_type,
            ip_address="192.0.2.1",
            status=status,
        )
    )


def add_alert(
    session: Session,
    device_id: str,
    message: str,
    timestamp: datetime,
) -> None:
    session.add(
        AlertRow(device_id=device_id, message=message, timestamp=timestamp)
    )


def test_grouped_device_totals_cover_supported_types(db_session: Session) -> None:
    add_device(db_session, "RTR-1", "router", "online")
    add_device(db_session, "RTR-2", "router", "offline")
    add_device(db_session, "SWT-1", "switch", "online")
    add_device(db_session, "SRV-1", "server", "offline")
    db_session.flush()

    analytics = SQLAlchemyDeviceAnalyticsRepository(
        db_session
    ).get_device_analytics()

    assert (analytics.total_devices, analytics.online_devices, analytics.offline_devices) == (
        4,
        2,
        2,
    )
    assert [
        (item.device_type, item.online_count, item.offline_count, item.total_count)
        for item in analytics.devices_by_type
    ] == [
        ("router", 1, 1, 2),
        ("switch", 1, 0, 1),
        ("server", 0, 1, 1),
    ]


def test_left_join_includes_devices_without_alerts(db_session: Session) -> None:
    add_device(db_session, "RTR-1")
    add_device(db_session, "SWT-1", "switch")
    add_alert(
        db_session,
        "RTR-1",
        "single alert",
        datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    db_session.flush()

    analytics = SQLAlchemyDeviceAnalyticsRepository(
        db_session
    ).get_device_analytics()

    assert {
        item.device_id: item.alert_count for item in analytics.alerts_by_device
    } == {"RTR-1": 1, "SWT-1": 0}
    assert analytics.repeated_alert_devices == []


def test_having_returns_only_devices_with_repeated_alerts(
    db_session: Session,
) -> None:
    add_device(db_session, "RTR-1")
    add_device(db_session, "SWT-1", "switch")
    created = datetime(2026, 1, 1, tzinfo=timezone.utc)
    add_alert(db_session, "RTR-1", "first", created)
    add_alert(db_session, "RTR-1", "second", created + timedelta(seconds=1))
    add_alert(db_session, "SWT-1", "single", created)
    db_session.flush()

    analytics = SQLAlchemyDeviceAnalyticsRepository(
        db_session
    ).get_device_analytics()

    assert [
        (item.device_id, item.device_name, item.alert_count)
        for item in analytics.repeated_alert_devices
    ] == [("RTR-1", "RTR-1 name", 2)]


def test_latest_alert_subquery_returns_newest_per_device(
    db_session: Session,
) -> None:
    add_device(db_session, "RTR-1")
    add_device(db_session, "SWT-1", "switch")
    created = datetime(2026, 1, 1, tzinfo=timezone.utc)
    add_alert(db_session, "RTR-1", "old", created)
    add_alert(db_session, "RTR-1", "new", created + timedelta(hours=1))
    add_alert(db_session, "SWT-1", "switch latest", created + timedelta(minutes=30))
    db_session.flush()

    analytics = SQLAlchemyDeviceAnalyticsRepository(
        db_session
    ).get_device_analytics()

    assert [(item.device_id, item.message) for item in analytics.latest_alerts] == [
        ("RTR-1", "new"),
        ("SWT-1", "switch latest"),
    ]
    assert analytics.latest_alerts[0].device_name == "RTR-1 name"


def test_empty_database_returns_zeroes_and_empty_alert_results(
    db_session: Session,
) -> None:
    analytics = SQLAlchemyDeviceAnalyticsRepository(
        db_session
    ).get_device_analytics()

    assert (
        analytics.total_devices,
        analytics.online_devices,
        analytics.offline_devices,
        analytics.total_alerts,
    ) == (0, 0, 0, 0)
    assert [
        (item.device_type, item.total_count) for item in analytics.devices_by_type
    ] == [("router", 0), ("switch", 0), ("server", 0)]
    assert analytics.alerts_by_device == []
    assert analytics.repeated_alert_devices == []
    assert analytics.latest_alerts == []


def test_analytics_endpoint_returns_data_and_request_trace(
    client: TestClient,
) -> None:
    created = client.post(
        "/devices",
        json={
            "device_id": "RTR-ANALYTICS",
            "name": "Analytics Router",
            "device_type": "router",
            "ip_address": "192.0.2.20",
        },
    )
    assert created.status_code == 201
    changed = client.patch(
        "/devices/RTR-ANALYTICS/status", json={"status": "offline"}
    )
    assert changed.status_code == 200

    response = client.get(
        "/analytics/devices", headers={"X-Request-ID": "H7-Analytics-01"}
    )

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "H7-Analytics-01"
    payload = response.json()
    assert payload["total_devices"] == 1
    assert payload["offline_devices"] == 1
    assert payload["total_alerts"] == 1
    assert payload["alerts_by_device"][0]["alert_count"] == 1
    assert payload["latest_alerts"][0]["device_id"] == "RTR-ANALYTICS"


def test_demo_seed_is_repeatable_and_cleanup_preserves_existing_alerts(
    db_session: Session,
) -> None:
    for device_id in {device_id for device_id, _ in DEMO_ALERTS}:
        if db_session.get(DeviceRow, device_id) is None:
            add_device(db_session, device_id)
    add_alert(
        db_session,
        "RTR-401",
        "pre-existing learner alert",
        datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    db_session.flush()

    first_ids = seed_demo_alerts(db_session)
    second_ids = seed_demo_alerts(db_session)

    assert len(first_ids) == 4
    assert second_ids == first_ids
    assert db_session.scalar(select(AlertRow).where(AlertRow.message == "pre-existing learner alert"))

    removed_ids = cleanup_demo_alerts(db_session)

    assert removed_ids == first_ids
    assert db_session.scalar(select(AlertRow).where(AlertRow.message == "pre-existing learner alert"))
    assert db_session.scalars(
        select(AlertRow).where(AlertRow.message.like("[DEMO-H7]%"))
    ).all() == []
