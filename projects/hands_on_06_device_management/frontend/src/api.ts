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
