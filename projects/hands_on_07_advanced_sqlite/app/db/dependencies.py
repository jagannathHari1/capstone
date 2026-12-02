from fastapi import Depends
from sqlalchemy.orm import Session

from ..repositories.analytics import SQLAlchemyDeviceAnalyticsRepository
from ..repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from ..services.analytics import DeviceAnalyticsService
from ..services.device_service import DeviceService
from .database import get_session


def get_device_service(
    session: Session = Depends(get_session, scope="function"),
) -> DeviceService:
    return DeviceService(SQLAlchemyDeviceRepository(session))


def get_device_analytics_service(
    session: Session = Depends(get_session, scope="function"),
) -> DeviceAnalyticsService:
    return DeviceAnalyticsService(SQLAlchemyDeviceAnalyticsRepository(session))
