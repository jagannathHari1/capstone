import ipaddress
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]


class DeviceCreate(BaseModel):
    device_id: str = Field(..., examples=["RTR-101"])
    name: str = Field(..., examples=["Branch Router"])
    device_type: DeviceType = Field(..., examples=["router"])
    ip_address: str = Field(..., examples=["192.168.10.1"])
    status: DeviceStatus = "online"

    @field_validator("ip_address")
    @classmethod
    def validate_ipv4(cls, value: str) -> str:
        try:
            address = ipaddress.ip_address(value)
        except ValueError as exc:
            raise ValueError("ip_address must be a valid IPv4 address") from exc
        if not isinstance(address, ipaddress.IPv4Address):
            raise ValueError("ip_address must be a valid IPv4 address")
        return value


class DeviceResponse(DeviceCreate):
    model_config = ConfigDict(from_attributes=True)


class StatusUpdate(BaseModel):
    status: DeviceStatus = Field(..., examples=["offline"])


class AlertResponse(BaseModel):
    device_id: str
    message: str
    timestamp: datetime


class DeviceSummary(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[str]


class DeviceTypeStatusCount(BaseModel):
    device_type: DeviceType
    online_count: int
    offline_count: int
    total_count: int


class AlertCountByDevice(BaseModel):
    device_id: str
    device_name: str
    alert_count: int


class LatestDeviceAlert(BaseModel):
    id: int
    device_id: str
    device_name: str | None
    message: str
    timestamp: datetime


class DeviceAnalytics(BaseModel):
    total_devices: int
    online_devices: int
    offline_devices: int
    devices_by_type: list[DeviceTypeStatusCount]
    total_alerts: int
    alerts_by_device: list[AlertCountByDevice]
    repeated_alert_devices: list[AlertCountByDevice]
    latest_alerts: list[LatestDeviceAlert]


class ProbeResponse(BaseModel):
    device_id: str
    reachable: bool
    simulated: bool
