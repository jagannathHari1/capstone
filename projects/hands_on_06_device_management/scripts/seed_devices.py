from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.orm import Session


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.db.database import Base, SessionLocal, engine
from app.db import models as _models
from app.models import DeviceResponse, DeviceStatus, DeviceType
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository


@dataclass(frozen=True)
class SeedDevice:
    name: str
    device_type: DeviceType
    ip_address: str
    status: DeviceStatus


DEMO_DEVICES = (
    SeedDevice("Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
    SeedDevice("Branch-Router-02", "router", "192.168.60.12", "offline"),
    SeedDevice("Office-Router-03", "router", "192.168.60.13", "online"),
    SeedDevice("Edge-Router-04", "router", "192.168.60.14", "online"),
    SeedDevice("Lab-Router-05", "router", "192.168.60.15", "offline"),
    SeedDevice("Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
    SeedDevice("Floor-Switch-02", "switch", "10.20.60.22", "online"),
    SeedDevice("Branch-Switch-03", "switch", "10.20.60.23", "offline"),
    SeedDevice("Lab-Switch-04", "switch", "10.20.60.24", "online"),
    SeedDevice("Access-Switch-05", "switch", "10.20.60.25", "online"),
    SeedDevice("App-Server-01", "server", "172.16.60.31", "online"),
    SeedDevice("Database-Server-02", "server", "172.16.60.32", "online"),
    SeedDevice("Backup-Server-03", "server", "172.16.60.33", "offline"),
    SeedDevice("File-Server-04", "server", "172.16.60.34", "online"),
    SeedDevice("Monitoring-Server-05", "server", "172.16.60.35", "online"),
)


def seed_devices(session: Session) -> tuple[int, int]:
    repository = SQLAlchemyDeviceRepository(session)
    existing = repository.list_devices()
    existing_names = {device.name for device in existing}
    existing_ips = {device.ip_address for device in existing}
    inserted = 0
    skipped = 0

    for index, seed in enumerate(DEMO_DEVICES, start=1):
        if seed.name in existing_names or seed.ip_address in existing_ips:
            skipped += 1
            continue

        base_id = f"H5-DEMO-{index:03d}"
        device_id = base_id
        suffix = 2
        while repository.get_device(device_id) is not None:
            device_id = f"{base_id}-{suffix}"
            suffix += 1

        repository.add_device(
            DeviceResponse(
                device_id=device_id,
                name=seed.name,
                device_type=seed.device_type,
                ip_address=seed.ip_address,
                status=seed.status,
            )
        )
        existing_names.add(seed.name)
        existing_ips.add(seed.ip_address)
        inserted += 1

    session.commit()
    return inserted, skipped


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        inserted, skipped = seed_devices(session)
    print(f"Seed complete: inserted={inserted}, skipped={skipped}")


if __name__ == "__main__":
    main()
