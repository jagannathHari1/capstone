from collections.abc import Iterator
from datetime import datetime
import io
import json
import logging
import re

import pytest
import structlog
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.db.database import get_session, session_dependency
from app.db.dependencies import get_device_service
from app.logging_config import configure_logging
from app.main import app


@pytest.fixture
def client(session_factory: sessionmaker[Session]):
    configure_logging()

    def override_get_session():
        yield from session_dependency(session_factory)

    app.dependency_overrides[get_session] = override_get_session
    test_client = TestClient(app)
    yield test_client
    test_client.close()
    app.dependency_overrides.clear()


@pytest.fixture
def log_capture() -> Iterator[io.StringIO]:
    configure_logging()
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger = logging.getLogger("netpulse")
    logger.addHandler(handler)
    yield stream
    logger.removeHandler(handler)
    handler.close()


def json_events(output: str) -> list[dict[str, object]]:
    return [json.loads(line) for line in output.splitlines() if line.startswith("{")]


def read_events(stream: io.StringIO) -> list[dict[str, object]]:
    output = stream.getvalue()
    stream.seek(0)
    stream.truncate(0)
    return json_events(output)


def make_device(device_id: str = "RTR-401") -> dict[str, str]:
    return {
        "device_id": device_id,
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.41",
        "status": "online",
    }


def test_generated_supplied_and_invalid_request_ids(client: TestClient) -> None:
    generated = client.get("/health")
    assert re.fullmatch(r"[a-f0-9]{32}", generated.headers["X-Request-ID"])

    supplied = client.get("/health", headers={"X-Request-ID": "lab-trace-101"})
    assert supplied.headers["X-Request-ID"] == "lab-trace-101"

    maximum_length_id = "A" * 64
    maximum_length = client.get(
        "/health",
        headers={"X-Request-ID": maximum_length_id},
    )
    assert maximum_length.headers["X-Request-ID"] == maximum_length_id

    for invalid_value in ("", "A" * 65, "bad id/with?secret"):
        invalid = client.get("/health", headers={"X-Request-ID": invalid_value})
        assert invalid.headers["X-Request-ID"] != invalid_value
        assert re.fullmatch(r"[a-f0-9]{32}", invalid.headers["X-Request-ID"])


def test_openapi_documents_optional_request_id_on_each_route(
    client: TestClient,
) -> None:
    schema = client.get("/openapi.json").json()
    operations = [
        operation
        for path_item in schema["paths"].values()
        for method, operation in path_item.items()
        if method in {"get", "post", "patch"}
    ]
    assert len(operations) == 8
    for operation in operations:
        request_id = next(
            parameter
            for parameter in operation["parameters"]
            if parameter["name"] == "X-Request-ID"
        )
        assert request_id["in"] == "header"
        assert request_id["required"] is False


def test_unmatched_request_logs_path_without_query_string(
    client: TestClient, log_capture: io.StringIO
) -> None:
    response = client.get(
        "/not-found?secret=query-value",
        headers={"X-Request-ID": "lab-trace-path"},
    )
    assert response.status_code == 404
    events = read_events(log_capture)
    completion = next(
        event for event in events if event["event"] == "request_completed"
    )
    assert completion["path"] == "/not-found"
    assert "query-value" not in json.dumps(completion)


def test_registration_transition_and_completion_share_request_id(
    client: TestClient, log_capture: io.StringIO
) -> None:
    request_id = "lab-trace-401"
    registered = client.post(
        "/devices",
        json=make_device(),
        headers={"X-Request-ID": request_id},
    )
    assert registered.status_code == 201
    assert registered.headers["X-Request-ID"] == request_id
    registration_events = read_events(log_capture)
    registration_by_name = {
        event["event"]: event for event in registration_events
    }
    assert (
        registration_by_name["device_registration_requested"]["request_id"]
        == request_id
    )
    assert registration_by_name["device_registered"]["request_id"] == request_id

    updated = client.patch(
        "/devices/RTR-401/status",
        json={"status": "offline"},
        headers={"X-Request-ID": request_id},
    )
    assert updated.status_code == 200
    assert updated.headers["X-Request-ID"] == request_id
    transition_events = read_events(log_capture)
    transition_by_name = {event["event"]: event for event in transition_events}
    for event_name in (
        "device_status_changed",
        "offline_alert_created",
        "request_completed",
    ):
        event = transition_by_name[event_name]
        assert event["request_id"] == request_id
        assert event["level"] == "info"
        assert "timestamp" in event
    assert transition_by_name["request_completed"]["status_code"] == 200

    repeated = client.patch(
        "/devices/RTR-401/status",
        json={"status": "offline"},
        headers={"X-Request-ID": request_id},
    )
    assert repeated.status_code == 200
    repeated_events = read_events(log_capture)
    assert not any(
        event["event"] == "offline_alert_created" for event in repeated_events
    )
    alerts = client.get("/alerts")
    assert len(alerts.json()) == 1
    assert client.get("/devices/RTR-401").json()["status"] == "offline"


def test_domain_errors_and_validation_keep_statuses_and_trace_headers(
    client: TestClient, log_capture: io.StringIO
) -> None:
    request_id = "lab-trace-404"
    missing = client.get(
        "/devices/unknown-404",
        headers={"X-Request-ID": request_id},
    )
    assert missing.status_code == 404
    assert missing.headers["X-Request-ID"] == request_id
    missing_events = read_events(log_capture)
    warnings = [
        event
        for event in missing_events
        if event["level"] == "warning" and event["event"] == "device_not_found"
    ]
    assert len(warnings) == 1
    assert warnings[0]["device_id"] == "unknown-404"
    assert any(
        event["event"] == "request_completed" and event["status_code"] == 404
        for event in missing_events
    )

    created = client.post("/devices", json=make_device())
    assert created.status_code == 201
    read_events(log_capture)
    duplicate = client.post("/devices", json=make_device())
    assert duplicate.status_code == 409
    duplicate_events = read_events(log_capture)
    assert (
        sum(event["event"] == "device_already_exists" for event in duplicate_events)
        == 1
    )

    invalid = client.patch(
        "/devices/RTR-401/status",
        json={"status": "unknown"},
        headers={"X-Request-ID": request_id},
    )
    assert invalid.status_code == 422
    assert invalid.headers["X-Request-ID"] == request_id
    validation_events = read_events(log_capture)
    assert any(
        event["event"] == "request_completed" and event["status_code"] == 422
        for event in validation_events
    )


def test_structured_events_do_not_log_unvalidated_device_ids(
    client: TestClient, log_capture: io.StringIO
) -> None:
    unsafe_id = "credential-like value"
    response = client.post("/devices", json=make_device(unsafe_id))
    assert response.status_code == 201
    output = log_capture.getvalue()
    assert unsafe_id not in output
    assert '"device_id": "***"' in output


def test_sensitive_fields_are_redacted_in_rendered_json(
    log_capture: io.StringIO,
) -> None:
    structlog.get_logger("netpulse").info(
        "redaction_demo",
        token="DEMO-DO-NOT-USE",
        device_id="RTR-TEST",
        Authorization="fake-header",
    )
    output = log_capture.getvalue()
    assert "DEMO-DO-NOT-USE" not in output
    assert "fake-header" not in output
    record = json_events(output)[0]
    assert record["token"] == "***"
    assert record["Authorization"] == "***"
    assert record["device_id"] == "RTR-TEST"
    datetime.fromisoformat(str(record["timestamp"]).replace("Z", "+00:00"))


def test_unexpected_error_is_safe_and_keeps_request_id_header(
    client: TestClient, log_capture: io.StringIO
) -> None:
    def fail_service():
        raise RuntimeError("sensitive exception detail")

    app.dependency_overrides[get_device_service] = fail_service
    failing_client = TestClient(app, raise_server_exceptions=False)
    response = failing_client.get(
        "/devices",
        headers={"X-Request-ID": "lab-trace-500"},
    )
    failing_client.close()

    assert response.status_code == 500
    assert response.headers["X-Request-ID"] == "lab-trace-500"
    output = log_capture.getvalue()
    events = json_events(output)
    failure = next(event for event in events if event["event"] == "request_failed")
    completed = next(event for event in events if event["event"] == "request_completed")
    assert failure["error_type"] == "RuntimeError"
    assert "stack_trace" in failure
    assert "sensitive exception detail" not in output
    assert completed["status_code"] == 500
