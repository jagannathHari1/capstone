from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.database import Base, SessionLocal, engine
from app.db import models as _models
from app.db.models import AlertRow, DeviceRow


DEMO_PREFIX = "[DEMO-H7]"
DEMO_ALERTS = (
    ("RTR-401", f"{DEMO_PREFIX} Repeated link latency detected (1)"),
    ("RTR-401", f"{DEMO_PREFIX} Repeated link latency detected (2)"),
    ("H5-DEMO-001", f"{DEMO_PREFIX} Packet loss warning"),
    ("H5-DEMO-013", f"{DEMO_PREFIX} High interface errors"),
)


def seed_demo_alerts(session: Session) -> list[int]:
    required_device_ids = {device_id for device_id, _ in DEMO_ALERTS}
    existing_device_ids = set(
        session.scalars(
            select(DeviceRow.device_id).where(
                DeviceRow.device_id.in_(required_device_ids)
            )
        ).all()
    )
    missing_device_ids = required_device_ids - existing_device_ids
    if missing_device_ids:
        missing = ", ".join(sorted(missing_device_ids))
        raise RuntimeError(f"Demo alerts require existing devices: {missing}")

    existing_messages = set(
        session.scalars(
            select(AlertRow.message).where(AlertRow.message.like(f"{DEMO_PREFIX}%"))
        ).all()
    )
    first_timestamp = datetime.now(timezone.utc)
    for offset, (device_id, message) in enumerate(DEMO_ALERTS):
        if message not in existing_messages:
            session.add(
                AlertRow(
                    device_id=device_id,
                    message=message,
                    timestamp=first_timestamp + timedelta(seconds=offset),
                )
            )

    session.flush()
    return list(
        session.scalars(
            select(AlertRow.id)
            .where(AlertRow.message.like(f"{DEMO_PREFIX}%"))
            .order_by(AlertRow.id)
        ).all()
    )


def main() -> None:
    Base.metadata.create_all(bind=engine)
    for index in _models.AlertRow.__table__.indexes:
        index.create(bind=engine, checkfirst=True)
    with SessionLocal() as session:
        demo_ids = seed_demo_alerts(session)
        session.commit()
    print(f"Demo alerts present (repeatable): {demo_ids}")


if __name__ == "__main__":
    main()
