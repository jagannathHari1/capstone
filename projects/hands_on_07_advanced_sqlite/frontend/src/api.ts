export type DeviceType = 'router' | 'switch' | 'server'
export type DeviceStatus = 'online' | 'offline'
export type StatusFilter = DeviceStatus | 'all'
export type DeviceTypeFilter = DeviceType | 'all'

export interface Device {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

export type DeviceCreateInput = Device

export interface DeviceSummary {
  total_devices: number
  online_count: number
  offline_count: number
  device_types: string[]
}

export interface DeviceTypeStatusCount {
  device_type: DeviceType
  online_count: number
  offline_count: number
  total_count: number
}

export interface AlertCountByDevice {
  device_id: string
  device_name: string
  alert_count: number
}

export interface LatestDeviceAlert {
  id: number
  device_id: string
  device_name: string | null
  message: string
  timestamp: string
}

export interface DeviceAnalytics {
  total_devices: number
  online_devices: number
  offline_devices: number
  devices_by_type: DeviceTypeStatusCount[]
  total_alerts: number
  alerts_by_device: AlertCountByDevice[]
  repeated_alert_devices: AlertCountByDevice[]
  latest_alerts: LatestDeviceAlert[]
}

export interface DeviceFilters {
  search: string
  status: StatusFilter
  deviceType: DeviceTypeFilter
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function parseDevice(value: unknown): Device {
  if (
    !isRecord(value) ||
    typeof value.device_id !== 'string' ||
    typeof value.name !== 'string' ||
    (value.device_type !== 'router' &&
      value.device_type !== 'switch' &&
      value.device_type !== 'server') ||
    typeof value.ip_address !== 'string' ||
    (value.status !== 'online' && value.status !== 'offline')
  ) {
    throw new Error('The devices API returned an invalid device record.')
  }

  return {
    device_id: value.device_id,
    name: value.name,
    device_type: value.device_type,
    ip_address: value.ip_address,
    status: value.status,
  }
}

function parseDevices(value: unknown): Device[] {
  if (!Array.isArray(value)) {
    throw new Error('The devices API returned an unexpected response.')
  }
  return value.map(parseDevice)
}

function parseSummary(value: unknown): DeviceSummary {
  if (
    !isRecord(value) ||
    typeof value.total_devices !== 'number' ||
    typeof value.online_count !== 'number' ||
    typeof value.offline_count !== 'number' ||
    !Array.isArray(value.device_types) ||
    !value.device_types.every((type) => typeof type === 'string')
  ) {
    throw new Error('The device summary API returned an invalid response.')
  }

  return {
    total_devices: value.total_devices,
    online_count: value.online_count,
    offline_count: value.offline_count,
    device_types: value.device_types,
  }
}

function isCount(value: unknown): value is number {
  return typeof value === 'number' && Number.isInteger(value) && value >= 0
}

function isDeviceType(value: unknown): value is DeviceType {
  return value === 'router' || value === 'switch' || value === 'server'
}

function parseDeviceTypeCounts(value: unknown): DeviceTypeStatusCount {
  if (
    !isRecord(value) ||
    !isDeviceType(value.device_type) ||
    !isCount(value.online_count) ||
    !isCount(value.offline_count) ||
    !isCount(value.total_count)
  ) {
    throw new Error('The device analytics API returned invalid type counts.')
  }

  return {
    device_type: value.device_type,
    online_count: value.online_count,
    offline_count: value.offline_count,
    total_count: value.total_count,
  }
}

function parseAlertCount(value: unknown): AlertCountByDevice {
  if (
    !isRecord(value) ||
    typeof value.device_id !== 'string' ||
    typeof value.device_name !== 'string' ||
    !isCount(value.alert_count)
  ) {
    throw new Error('The device analytics API returned an invalid alert count.')
  }

  return {
    device_id: value.device_id,
    device_name: value.device_name,
    alert_count: value.alert_count,
  }
}

function parseLatestAlert(value: unknown): LatestDeviceAlert {
  if (
    !isRecord(value) ||
    !isCount(value.id) ||
    typeof value.device_id !== 'string' ||
    (value.device_name !== null && typeof value.device_name !== 'string') ||
    typeof value.message !== 'string' ||
    typeof value.timestamp !== 'string' ||
    Number.isNaN(Date.parse(value.timestamp))
  ) {
    throw new Error('The device analytics API returned an invalid latest alert.')
  }

  return {
    id: value.id,
    device_id: value.device_id,
    device_name: value.device_name,
    message: value.message,
    timestamp: value.timestamp,
  }
}

function parseDeviceAnalytics(value: unknown): DeviceAnalytics {
  if (
    !isRecord(value) ||
    !isCount(value.total_devices) ||
    !isCount(value.online_devices) ||
    !isCount(value.offline_devices) ||
    !Array.isArray(value.devices_by_type) ||
    !isCount(value.total_alerts) ||
    !Array.isArray(value.alerts_by_device) ||
    !Array.isArray(value.repeated_alert_devices) ||
    !Array.isArray(value.latest_alerts)
  ) {
    throw new Error('The device analytics API returned an invalid response.')
  }

  return {
    total_devices: value.total_devices,
    online_devices: value.online_devices,
    offline_devices: value.offline_devices,
    devices_by_type: value.devices_by_type.map(parseDeviceTypeCounts),
    total_alerts: value.total_alerts,
    alerts_by_device: value.alerts_by_device.map(parseAlertCount),
    repeated_alert_devices: value.repeated_alert_devices.map(parseAlertCount),
    latest_alerts: value.latest_alerts.map(parseLatestAlert),
  }
}

async function errorMessage(response: Response): Promise<string> {
  if (response.status === 409) {
    return 'A device with this ID already exists.'
  }

  if (response.status === 422) {
    const payload: unknown = await response.json()
    if (isRecord(payload) && Array.isArray(payload.detail)) {
      const messages = payload.detail
        .filter(isRecord)
        .map((item) => item.msg)
        .filter((message): message is string => typeof message === 'string')
      if (messages.length > 0) {
        return messages.join(' ')
      }
    }
    return 'The device details did not pass validation.'
  }

  return `Request failed (HTTP ${response.status}).`
}

async function readJson(response: Response): Promise<unknown> {
  if (!response.ok) {
    throw new Error(await errorMessage(response))
  }
  return response.json()
}

export async function fetchDevices(
  filters: DeviceFilters,
  signal: AbortSignal,
): Promise<Device[]> {
  const parameters = new URLSearchParams()
  const search = filters.search.trim()

  if (search) parameters.set('search', search)
  if (filters.status !== 'all') parameters.set('status', filters.status)
  if (filters.deviceType !== 'all') {
    parameters.set('device_type', filters.deviceType)
  }

  const query = parameters.toString()
  const response = await fetch(query ? `/devices?${query}` : '/devices', {
    signal,
  })
  return parseDevices(await readJson(response))
}

export async function fetchDeviceSummary(
  signal: AbortSignal,
): Promise<DeviceSummary> {
  const response = await fetch('/devices/summary', { signal })
  return parseSummary(await readJson(response))
}

export async function fetchDeviceAnalytics(
  signal: AbortSignal,
): Promise<DeviceAnalytics> {
  const response = await fetch('/analytics/devices', { signal })
  return parseDeviceAnalytics(await readJson(response))
}

export async function registerDevice(
  device: DeviceCreateInput,
): Promise<Device> {
  const response = await fetch('/devices', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(device),
  })
  return parseDevice(await readJson(response))
}
