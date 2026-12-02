from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.models import AlertRow
from scripts.seed_demo_alerts import DEMO_PREFIX


def cleanup_demo_alerts(session: Session) -> list[int]:
    demo_ids = list(
        session.scalars(
            select(AlertRow.id)
            .where(AlertRow.message.like(f"{DEMO_PREFIX}%"))
            .order_by(AlertRow.id)
        ).all()
    )
    if demo_ids:
        session.execute(delete(AlertRow).where(AlertRow.id.in_(demo_ids)))
        session.flush()
    return demo_ids


def main() -> None:
    with SessionLocal() as session:
        demo_ids = cleanup_demo_alerts(session)
        session.commit()
    print(f"Removed {len(demo_ids)} H7 demo alerts: {demo_ids}")


if __name__ == "__main__":
    main()
