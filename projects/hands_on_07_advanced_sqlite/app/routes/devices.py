from fastapi import APIRouter, Depends, Query, status
import structlog

from ..db.dependencies import get_device_analytics_service, get_device_service
from ..logging_config import safe_device_id
from ..models import (
    AlertResponse,
    DeviceAnalytics,
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceSummary,
    DeviceType,
    ProbeResponse,
    StatusUpdate,
)
from ..services.device_service import DeviceService
from ..services.analytics import DeviceAnalyticsService
from ..services.probe import simulate_device_probe


logger = structlog.get_logger("netpulse")


def create_devices_router() -> APIRouter:
    router = APIRouter()

    @router.get("/analytics/devices", response_model=DeviceAnalytics)
    def get_device_analytics(
        service: DeviceAnalyticsService = Depends(get_device_analytics_service),
    ) -> DeviceAnalytics:
        return service.get_device_analytics()

    @router.post(
        "/devices",
        response_model=DeviceResponse,
        status_code=status.HTTP_201_CREATED,
        responses={409: {"description": "A device with this ID already exists"}},
    )
    def register_device(
        device: DeviceCreate,
        service: DeviceService = Depends(get_device_service),
    ) -> DeviceResponse:
        logger.info(
            "device_registration_requested",
            device_id=safe_device_id(device.device_id),
        )
        return service.register(device)

    @router.get("/devices", response_model=list[DeviceResponse])
    def list_devices(
        status_filter: DeviceStatus | None = Query(default=None, alias="status"),
        device_type: DeviceType | None = None,
        search: str | None = None,
        limit: int | None = Query(default=None, ge=1, le=100),
        offset: int | None = Query(default=None, ge=0),
        service: DeviceService = Depends(get_device_service),
    ) -> list[DeviceResponse]:
        return service.list(
            status=status_filter,
            device_type=device_type,
            search=search,
            limit=limit,
            offset=offset,
        )

    @router.get("/devices/summary", response_model=DeviceSummary)
    def get_device_summary(
        service: DeviceService = Depends(get_device_service),
    ) -> DeviceSummary:
        return service.get_device_summary()

    @router.get(
        "/devices/{device_id}/probe",
        response_model=ProbeResponse,
        responses={404: {"description": "Device not found"}},
    )
    async def probe_device(
        device_id: str,
        service: DeviceService = Depends(get_device_service),
    ) -> ProbeResponse:
        service.get_device(device_id)
        return await simulate_device_probe(device_id)

    @router.get(
        "/devices/{device_id}",
        response_model=DeviceResponse,
        responses={404: {"description": "Device not found"}},
    )
    def get_device(
        device_id: str,
        service: DeviceService = Depends(get_device_service),
    ) -> DeviceResponse:
        return service.get_device(device_id)

    @router.patch(
        "/devices/{device_id}/status",
        response_model=DeviceResponse,
        responses={404: {"description": "Device not found"}},
    )
    def update_device_status(
        device_id: str,
        update: StatusUpdate,
        service: DeviceService = Depends(get_device_service),
    ) -> DeviceResponse:
        return service.update_status(device_id, update.status)

    @router.get("/alerts", response_model=list[AlertResponse])
    def list_alerts(
        service: DeviceService = Depends(get_device_service),
    ) -> list[AlertResponse]:
        return service.list_alerts()

    @router.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return router
