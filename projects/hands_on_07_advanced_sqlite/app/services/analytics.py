from ..models import DeviceAnalytics
from ..repositories.analytics import SQLAlchemyDeviceAnalyticsRepository


class DeviceAnalyticsService:
    def __init__(self, repository: SQLAlchemyDeviceAnalyticsRepository) -> None:
        self.repository = repository

    def get_device_analytics(self) -> DeviceAnalytics:
        return self.repository.get_device_analytics()
