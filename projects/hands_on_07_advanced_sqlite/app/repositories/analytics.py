from datetime import timezone

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from ..db.models import AlertRow, DeviceRow
from ..models import (
    AlertCountByDevice,
    DeviceAnalytics,
    DeviceTypeStatusCount,
    LatestDeviceAlert,
)


DEVICE_TYPES = ("router", "switch", "server")


class SQLAlchemyDeviceAnalyticsRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_device_analytics(self) -> DeviceAnalytics:
        known_device_type = or_(
            DeviceRow.device_type == "router",
            DeviceRow.device_type == "switch",
            DeviceRow.device_type == "server",
        )
        totals = self.session.execute(
            select(
                func.count(DeviceRow.device_id).label("total_devices"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                and_(
                                    DeviceRow.status == "online",
                                    known_device_type,
                                ),
                                1,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ).label("online_devices"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                and_(
                                    DeviceRow.status == "offline",
                                    known_device_type,
                                ),
                                1,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ).label("offline_devices"),
            )
        ).one()

        grouped_types = self.session.execute(
            select(
                DeviceRow.device_type,
                func.sum(
                    case((DeviceRow.status == "online", 1), else_=0)
                ).label("online_count"),
                func.sum(
                    case((DeviceRow.status == "offline", 1), else_=0)
                ).label("offline_count"),
                func.count(DeviceRow.device_id).label("total_count"),
            )
            .where(
                and_(
                    known_device_type,
                    or_(
                        DeviceRow.status == "online",
                        DeviceRow.status == "offline",
                    ),
                )
            )
            .group_by(DeviceRow.device_type)
            .order_by(DeviceRow.device_type)
        ).all()
        type_counts = {
            device_type: {
                "online_count": 0,
                "offline_count": 0,
                "total_count": 0,
            }
            for device_type in DEVICE_TYPES
        }
        for row in grouped_types:
            type_counts[row.device_type] = {
                "online_count": int(row.online_count or 0),
                "offline_count": int(row.offline_count or 0),
                "total_count": int(row.total_count or 0),
            }

        alerts_by_device_rows = self.session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                func.count(AlertRow.id).label("alert_count"),
            )
            .outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .order_by(func.count(AlertRow.id).desc(), DeviceRow.device_id)
        ).all()
        alerts_by_device = [
            AlertCountByDevice(
                device_id=row.device_id,
                device_name=row.name,
                alert_count=int(row.alert_count),
            )
            for row in alerts_by_device_rows
        ]

        repeated_alert_rows = self.session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                func.count(AlertRow.id).label("alert_count"),
            )
            .join(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .having(func.count(AlertRow.id) > 1)
            .order_by(func.count(AlertRow.id).desc(), DeviceRow.device_id)
        ).all()
        repeated_alert_devices = [
            AlertCountByDevice(
                device_id=row.device_id,
                device_name=row.name,
                alert_count=int(row.alert_count),
            )
            for row in repeated_alert_rows
        ]

        latest_alerts_by_device = (
            select(
                AlertRow.id.label("id"),
                AlertRow.device_id.label("device_id"),
                AlertRow.message.label("message"),
                AlertRow.timestamp.label("timestamp"),
                func.row_number()
                .over(
                    partition_by=AlertRow.device_id,
                    order_by=(AlertRow.timestamp.desc(), AlertRow.id.desc()),
                )
                .label("alert_rank"),
            )
            .subquery()
        )
        latest_alert_rows = self.session.execute(
            select(
                latest_alerts_by_device.c.id,
                latest_alerts_by_device.c.device_id,
                DeviceRow.name.label("device_name"),
                latest_alerts_by_device.c.message,
                latest_alerts_by_device.c.timestamp,
            )
            .select_from(latest_alerts_by_device)
            .outerjoin(
                DeviceRow,
                DeviceRow.device_id == latest_alerts_by_device.c.device_id,
            )
            .where(latest_alerts_by_device.c.alert_rank == 1)
            .order_by(
                latest_alerts_by_device.c.timestamp.desc(),
                latest_alerts_by_device.c.id.desc(),
            )
        ).all()
        latest_alerts = []
        for row in latest_alert_rows:
            timestamp = row.timestamp
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            latest_alerts.append(
                LatestDeviceAlert(
                    id=row.id,
                    device_id=row.device_id,
                    device_name=row.device_name,
                    message=row.message,
                    timestamp=timestamp,
                )
            )

        total_alerts = self.session.scalar(select(func.count(AlertRow.id))) or 0
        return DeviceAnalytics(
            total_devices=int(totals.total_devices or 0),
            online_devices=int(totals.online_devices or 0),
            offline_devices=int(totals.offline_devices or 0),
            devices_by_type=[
                DeviceTypeStatusCount(device_type=device_type, **type_counts[device_type])
                for device_type in DEVICE_TYPES
            ],
            total_alerts=int(total_alerts),
            alerts_by_device=alerts_by_device,
            repeated_alert_devices=repeated_alert_devices,
            latest_alerts=latest_alerts,
        )
