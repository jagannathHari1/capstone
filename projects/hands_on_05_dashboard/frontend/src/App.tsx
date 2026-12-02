import { useEffect, useMemo, useState } from 'react'
import './App.css'

type DeviceType = 'router' | 'switch' | 'server'
type DeviceStatus = 'online' | 'offline'

interface Device {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function isDevice(value: unknown): value is Device {
  if (!isRecord(value)) return false

  return (
    typeof value.device_id === 'string' &&
    typeof value.name === 'string' &&
    (value.device_type === 'router' ||
      value.device_type === 'switch' ||
      value.device_type === 'server') &&
    typeof value.ip_address === 'string' &&
    (value.status === 'online' || value.status === 'offline')
  )
}

function parseDevices(value: unknown): Device[] {
  if (!Array.isArray(value)) {
    throw new Error('The devices API returned an unexpected response.')
  }

  const devices: Device[] = []
  for (const candidate of value) {
    if (!isDevice(candidate)) {
      throw new Error('The devices API returned an invalid device record.')
    }
    devices.push(candidate)
  }
  return devices
}

function App() {
  const [devices, setDevices] = useState<Device[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const controller = new AbortController()

    async function loadDevices() {
      try {
        const response = await fetch('/devices', { signal: controller.signal })
        if (!response.ok) {
          throw new Error(`Could not load devices (HTTP ${response.status}).`)
        }
        const payload: unknown = await response.json()
        setDevices(parseDevices(payload))
      } catch (loadError) {
        if (loadError instanceof DOMException && loadError.name === 'AbortError') {
          return
        }
        setError(
          loadError instanceof Error
            ? loadError.message
            : 'An unexpected error occurred while loading devices.',
        )
      }
    }

    void loadDevices()
    return () => controller.abort()
  }, [])

  const counts = useMemo(() => {
    if (devices === null) return null
    return {
      total: devices.length,
      online: devices.filter((device) => device.status === 'online').length,
      offline: devices.filter((device) => device.status === 'offline').length,
    }
  }, [devices])

  return (
    <main className="dashboard-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="NetPulse dashboard home">
          <span className="brand-mark" aria-hidden="true">
            N
          </span>
          <span className="brand-copy">
            <strong>NETPULSE</strong>
            <span>NETWORK OPERATIONS</span>
          </span>
        </a>
        <span className="workspace-label">
          <span className="workspace-dot" aria-hidden="true" />
          Operations workspace
        </span>
      </header>

      <section className="welcome-panel" aria-labelledby="page-title">
        <div>
          <p className="eyebrow">INVENTORY OVERVIEW</p>
          <h1 id="page-title">Network devices</h1>
          <p className="welcome-copy">
            Monitor the devices connected to your network.
          </p>
        </div>
        <div className="source-indicator">
          <span className="source-indicator__icon" aria-hidden="true">
            API
          </span>
          <span>
            <strong>Live inventory</strong>
            <small>Synced from NetPulse API</small>
          </span>
        </div>
      </section>

      <section className="summary-grid" aria-label="Device summary">
        <article className="summary-card summary-card--total">
          <div className="summary-card__topline">
            <span className="summary-card__label">Total devices</span>
            <span className="summary-icon summary-icon--total" aria-hidden="true">
              <span />
            </span>
          </div>
          <p className="summary-card__value">{counts?.total ?? '—'}</p>
          <p className="summary-card__note">Across your network</p>
        </article>
        <article className="summary-card summary-card--online">
          <div className="summary-card__topline">
            <span className="summary-card__label">Online devices</span>
            <span className="summary-icon summary-icon--online" aria-hidden="true">
              <span />
            </span>
          </div>
          <p className="summary-card__value">{counts?.online ?? '—'}</p>
          <p className="summary-card__note">Currently reachable</p>
        </article>
        <article className="summary-card summary-card--offline">
          <div className="summary-card__topline">
            <span className="summary-card__label">Offline devices</span>
            <span className="summary-icon summary-icon--offline" aria-hidden="true">
              <span />
            </span>
          </div>
          <p className="summary-card__value">{counts?.offline ?? '—'}</p>
          <p className="summary-card__note">Require attention</p>
        </article>
      </section>

      <section className="inventory-panel" aria-labelledby="inventory-title">
        <div className="inventory-heading">
          <div>
            <p className="eyebrow">ASSET DIRECTORY</p>
            <h2 id="inventory-title">Device inventory</h2>
          </div>
          <span className="record-count">
            {counts === null
              ? 'Loading'
              : `${counts.total} ${counts.total === 1 ? 'device' : 'devices'}`}
          </span>
        </div>

        {devices === null && error === null && (
          <div className="state-message" role="status" aria-live="polite">
            <span className="loading-spinner" aria-hidden="true" />
            Loading network inventory...
          </div>
        )}

        {error !== null && (
          <div className="state-message state-message--error" role="alert">
            <strong>Unable to load the device inventory.</strong>
            <span>{error}</span>
          </div>
        )}

        {devices !== null && devices.length === 0 && error === null && (
          <div className="state-message" role="status">
            No devices are registered yet.
          </div>
        )}

        {devices !== null && devices.length > 0 && error === null && (
          <div className="table-scroll">
            <table>
              <caption className="visually-hidden">Network device inventory</caption>
              <thead>
                <tr>
                  <th scope="col">Device ID</th>
                  <th scope="col">Name</th>
                  <th scope="col">Type</th>
                  <th scope="col">IP address</th>
                  <th scope="col">Status</th>
                </tr>
              </thead>
              <tbody>
                {devices.map((device) => (
                  <tr key={device.device_id}>
                    <td>
                      <code className="device-id">{device.device_id}</code>
                    </td>
                    <td className="device-name">{device.name}</td>
                    <td>
                      <span className="device-type">
                        <span
                          className={`device-type__mark device-type__mark--${device.device_type}`}
                          aria-hidden="true"
                        />
                        {device.device_type}
                      </span>
                    </td>
                    <td className="ip-address">{device.ip_address}</td>
                    <td>
                      <span className={`status-pill status-pill--${device.status}`}>
                        <span className="status-pill__dot" aria-hidden="true" />
                        {device.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <footer className="inventory-footer">
          <span>Data is fetched from the NetPulse FastAPI service.</span>
          <span>Device IDs are shown exactly as stored.</span>
        </footer>
      </section>

      <footer className="page-footer">
        <span>NetPulse Network Monitoring</span>
        <span>Inventory dashboard</span>
      </footer>
    </main>
  )
}

export default App
