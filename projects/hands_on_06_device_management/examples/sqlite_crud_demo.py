from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import DeviceRow


def main() -> None:
    with TemporaryDirectory() as directory:
        database_path = Path(directory) / "crud-demo.db"
        engine = create_engine(
            f"sqlite:///{database_path}",
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(bind=engine)
        session_factory = sessionmaker(bind=engine, expire_on_commit=False)

        with session_factory() as session:
            device = DeviceRow(
                device_id="DEMO-1",
                name="CRUD Demo Device",
                device_type="server",
                ip_address="192.168.10.50",
                status="online",
            )
            session.add(device)
            session.commit()
            print(f"Create: saved {device.device_id}")

            saved = session.scalars(
                select(DeviceRow).where(DeviceRow.device_id == "DEMO-1")
            ).one()
            print(f"Read: found {saved.name}")

            saved.status = "offline"
            session.commit()
            print(f"Update: status is {saved.status}")

            session.delete(saved)
            session.commit()
            remaining = session.get(DeviceRow, "DEMO-1")
            print(f"Delete: record removed ({remaining is None})")

        engine.dispose()


if __name__ == "__main__":
    main()
