import { useEffect, useState, type FormEvent } from 'react'
import {
  fetchDeviceAnalytics,
  fetchDeviceSummary,
  fetchDevices,
  registerDevice,
  type Device,
  type DeviceAnalytics,
  type DeviceCreateInput,
  type DeviceSummary,
  type DeviceTypeFilter,
  type StatusFilter,
} from './api'
import './App.css'

function emptyDeviceForm(): DeviceCreateInput {
  return {
    device_id: '',
    name: '',
    device_type: 'router',
    ip_address: '',
    status: 'online',
  }
}

function errorText(error: unknown, fallback: string): string {
  return error instanceof Error ? error.message : fallback
}

function titleCase(value: string): string {
  return `${value.charAt(0).toUpperCase()}${value.slice(1)}`
}

function App() {
  const [devices, setDevices] = useState<Device[] | null>(null)
  const [summary, setSummary] = useState<DeviceSummary | null>(null)
  const [analytics, setAnalytics] = useState<DeviceAnalytics | null>(null)
  const [isAnalyticsLoading, setIsAnalyticsLoading] = useState(true)
  const [analyticsError, setAnalyticsError] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('all')
  const [deviceTypeFilter, setDeviceTypeFilter] =
    useState<DeviceTypeFilter>('all')
  const [refreshVersion, setRefreshVersion] = useState(0)
  const [isFormOpen, setIsFormOpen] = useState(false)
  const [form, setForm] = useState<DeviceCreateInput>(emptyDeviceForm)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [registrationError, setRegistrationError] = useState<string | null>(
    null,
  )
  const [registrationSuccess, setRegistrationSuccess] = useState<string | null>(
    null,
  )

  function beginReload() {
    setIsLoading(true)
    setError(null)
  }

  useEffect(() => {
    const controller = new AbortController()

    async function loadDashboard() {
      try {
        const [inventory, deviceSummary] = await Promise.all([
          fetchDevices(
            { search, status: statusFilter, deviceType: deviceTypeFilter },
            controller.signal,
          ),
          fetchDeviceSummary(controller.signal),
        ])
        if (controller.signal.aborted) return
        setDevices(inventory)
        setSummary(deviceSummary)
      } catch (loadError) {
        if (controller.signal.aborted) return
        setError(
          errorText(
            loadError,
            'An unexpected error occurred while loading the inventory.',
          ),
        )
      } finally {
        if (!controller.signal.aborted) setIsLoading(false)
      }
    }

    void loadDashboard()
    return () => controller.abort()
  }, [search, statusFilter, deviceTypeFilter, refreshVersion])

  useEffect(() => {
    const controller = new AbortController()

    async function loadAnalytics() {
      try {
        const result = await fetchDeviceAnalytics(controller.signal)
        if (controller.signal.aborted) return
        setAnalytics(result)
        setAnalyticsError(null)
      } catch (loadError) {
        if (controller.signal.aborted) return
        setAnalyticsError(
          errorText(
            loadError,
            'An unexpected error occurred while loading analytics.',
          ),
        )
      } finally {
        if (!controller.signal.aborted) setIsAnalyticsLoading(false)
      }
    }

    void loadAnalytics()
    return () => controller.abort()
  }, [refreshVersion])

  function closeForm() {
    setIsFormOpen(false)
    setRegistrationError(null)
  }

  async function submitDevice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setRegistrationError(null)
    setRegistrationSuccess(null)

    const device = {
      ...form,
      device_id: form.device_id.trim(),
      name: form.name.trim(),
      ip_address: form.ip_address.trim(),
    }

    if (!device.device_id || !device.name || !device.ip_address) {
      setRegistrationError('Complete all required fields before submitting.')
      return
    }

    setIsSubmitting(true)
    try {
      const registered = await registerDevice(device)
      setForm(emptyDeviceForm())
      setIsFormOpen(false)
      setRegistrationSuccess(`${registered.name} was added to the inventory.`)
      setAnalyticsError(null)
      setIsAnalyticsLoading(true)
      beginReload()
      setRefreshVersion((version) => version + 1)
    } catch (submitError) {
      setRegistrationError(
        errorText(
          submitError,
          'The device could not be registered. Check the connection and try again.',
        ),
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  function updateDeviceType(value: string) {
    if (value === 'router') {
      setForm((current) => ({ ...current, device_type: 'router' }))
    } else if (value === 'switch') {
      setForm((current) => ({ ...current, device_type: 'switch' }))
    } else if (value === 'server') {
      setForm((current) => ({ ...current, device_type: 'server' }))
    }
  }

  function updateDeviceStatus(value: string) {
    if (value === 'online') {
      setForm((current) => ({ ...current, status: 'online' }))
    } else if (value === 'offline') {
      setForm((current) => ({ ...current, status: 'offline' }))
    }
  }

  function clearFilters() {
    beginReload()
    setSearch('')
    setStatusFilter('all')
    setDeviceTypeFilter('all')
  }

  const hasFilters =
    search.trim() !== '' ||
    statusFilter !== 'all' ||
    deviceTypeFilter !== 'all'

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
            Monitor and manage the devices connected to your network.
          </p>
        </div>
        <div className="welcome-actions">
          <button
            className="button button--primary"
            type="button"
            aria-expanded={isFormOpen}
            aria-controls="add-device-form"
            onClick={() => {
              if (isFormOpen) {
                closeForm()
              } else {
                setIsFormOpen(true)
                setRegistrationSuccess(null)
              }
            }}
          >
            {isFormOpen ? 'Close form' : 'Add Device'}
          </button>
          <div className="source-indicator">
            <span className="source-indicator__icon" aria-hidden="true">
              API
            </span>
            <span>
              <strong>Live inventory</strong>
              <small>Synced from NetPulse API</small>
            </span>
          </div>
        </div>
      </section>

      {registrationSuccess !== null && (
        <div className="feedback feedback--success" role="status">
          {registrationSuccess}
        </div>
      )}

      {isFormOpen && (
        <section
          className="registration-panel"
          id="add-device-form"
          aria-labelledby="registration-title"
        >
          <div className="registration-heading">
            <div>
              <p className="eyebrow">DEVICE REGISTRATION</p>
              <h2 id="registration-title">Add a network device</h2>
            </div>
            <button
              className="button button--quiet"
              type="button"
              onClick={closeForm}
              disabled={isSubmitting}
            >
              Close
            </button>
          </div>
          <form onSubmit={submitDevice}>
            <div className="registration-fields">
              <label className="form-field">
                <span>Device ID</span>
                <input
                  autoComplete="off"
                  name="device_id"
                  required
                  value={form.device_id}
                  onChange={(event) => {
                    const value = event.currentTarget.value
                    setForm((current) => ({
                      ...current,
                      device_id: value,
                    }))
                  }}
                />
              </label>
              <label className="form-field">
                <span>Device name</span>
                <input
                  autoComplete="off"
                  name="name"
                  required
                  value={form.name}
                  onChange={(event) => {
                    const value = event.currentTarget.value
                    setForm((current) => ({
                      ...current,
                      name: value,
                    }))
                  }}
                />
              </label>
              <label className="form-field">
                <span>Device type</span>
                <select
                  name="device_type"
                  value={form.device_type}
                  onChange={(event) =>
                    updateDeviceType(event.currentTarget.value)
                  }
                >
                  <option value="router">Router</option>
                  <option value="switch">Switch</option>
                  <option value="server">Server</option>
                </select>
              </label>
              <label className="form-field">
                <span>IP address</span>
                <input
                  autoComplete="off"
                  inputMode="decimal"
                  name="ip_address"
                  placeholder="192.168.80.10"
                  required
                  value={form.ip_address}
                  onChange={(event) => {
                    const value = event.currentTarget.value
                    setForm((current) => ({
                      ...current,
                      ip_address: value,
                    }))
                  }}
                />
              </label>
              <label className="form-field">
                <span>Initial status</span>
                <select
                  name="status"
                  value={form.status}
                  onChange={(event) =>
                    updateDeviceStatus(event.currentTarget.value)
                  }
                >
                  <option value="online">Online</option>
                  <option value="offline">Offline</option>
                </select>
              </label>
            </div>
            {registrationError !== null && (
              <div className="feedback feedback--error" role="alert">
                {registrationError}
              </div>
            )}
            <div className="registration-actions">
              <button
                className="button button--quiet"
                type="button"
                onClick={closeForm}
                disabled={isSubmitting}
              >
                Cancel
              </button>
              <button
                className="button button--primary"
                type="submit"
                disabled={isSubmitting}
              >
                {isSubmitting ? 'Adding device...' : 'Register device'}
              </button>
            </div>
          </form>
        </section>
      )}

      <section className="summary-grid" aria-label="Device summary">
        <article className="summary-card summary-card--total">
          <div className="summary-card__topline">
            <span className="summary-card__label">Total devices</span>
            <span className="summary-icon summary-icon--total" aria-hidden="true">
              <span />
            </span>
          </div>
          <p className="summary-card__value">{summary?.total_devices ?? '—'}</p>
          <p className="summary-card__note">Across your network</p>
        </article>
        <article className="summary-card summary-card--online">
          <div className="summary-card__topline">
            <span className="summary-card__label">Online devices</span>
            <span className="summary-icon summary-icon--online" aria-hidden="true">
              <span />
            </span>
          </div>
          <p className="summary-card__value">{summary?.online_count ?? '—'}</p>
          <p className="summary-card__note">Currently reachable</p>
        </article>
        <article className="summary-card summary-card--offline">
          <div className="summary-card__topline">
            <span className="summary-card__label">Offline devices</span>
            <span className="summary-icon summary-icon--offline" aria-hidden="true">
              <span />
            </span>
          </div>
          <p className="summary-card__value">{summary?.offline_count ?? '—'}</p>
          <p className="summary-card__note">Require attention</p>
        </article>
      </section>

      <section
        className="analytics-section"
        aria-label="Network analytics"
        aria-busy={isAnalyticsLoading}
      >
        <div className="analytics-section__heading">
          <div>
            <p className="eyebrow">ADVANCED SQL INSIGHTS</p>
            <h2>Network analytics</h2>
          </div>
          {isAnalyticsLoading && analytics !== null && (
            <span className="record-count">Refreshing</span>
          )}
        </div>

        {analyticsError !== null && (
          <div className="feedback feedback--error" role="alert">
            <strong>Unable to load device analytics.</strong>
            <span>{analyticsError}</span>
          </div>
        )}

        {analytics === null && isAnalyticsLoading && (
          <div className="state-message" role="status" aria-live="polite">
            <span className="loading-spinner" aria-hidden="true" />
            Loading network analytics...
          </div>
        )}

        {analytics === null && !isAnalyticsLoading && analyticsError === null && (
          <div className="state-message" role="status">
            Analytics are not available.
          </div>
        )}

        {analytics !== null && (
          <div className="analytics-grid">
            <article className="analytics-panel">
              <div className="analytics-panel__heading">
                <div>
                  <p className="eyebrow">DEVICE DISTRIBUTION</p>
                  <h3>By device type and status</h3>
                </div>
                <span className="record-count">
                  {analytics.total_devices} devices
                </span>
              </div>

              <div className="distribution-list">
                {analytics.devices_by_type.map((counts) => {
                  const onlineWidth =
                    counts.total_count === 0
                      ? 0
                      : (counts.online_count / counts.total_count) * 100
                  const offlineWidth =
                    counts.total_count === 0
                      ? 0
                      : (counts.offline_count / counts.total_count) * 100

                  return (
                    <div className="distribution-row" key={counts.device_type}>
                      <span className="distribution-type">
                        {titleCase(counts.device_type)}
                      </span>
                      <div
                        className="distribution-bar"
                        role="img"
                        aria-label={`${titleCase(counts.device_type)}: ${counts.online_count} online, ${counts.offline_count} offline`}
                      >
                        <span
                          className="distribution-bar__online"
                          style={{ width: `${onlineWidth}%` }}
                        />
                        <span
                          className="distribution-bar__offline"
                          style={{ width: `${offlineWidth}%` }}
                        />
                      </div>
                      <span className="distribution-count">
                        <strong>{counts.online_count}</strong>
                        <span> online / </span>
                        <strong>{counts.offline_count}</strong>
                        <span> offline</span>
                      </span>
                    </div>
                  )
                })}
              </div>

              <div className="analytics-legend" aria-label="Status legend">
                <span>
                  <i className="analytics-legend__mark analytics-legend__mark--online" />
                  Online
                </span>
                <span>
                  <i className="analytics-legend__mark analytics-legend__mark--offline" />
                  Offline
                </span>
              </div>
            </article>

            <article className="analytics-panel">
              <div className="analytics-panel__heading">
                <div>
                  <p className="eyebrow">ALERT ANALYTICS</p>
                  <h3>Recent network events</h3>
                </div>
              </div>

              <div className="analytics-metrics">
                <div className="analytics-metric">
                  <span>Total alerts</span>
                  <strong>{analytics.total_alerts}</strong>
                </div>
                <div className="analytics-metric analytics-metric--repeat">
                  <span>Repeated-alert devices</span>
                  <strong>{analytics.repeated_alert_devices.length}</strong>
                </div>
              </div>

              <div className="alert-analytics-block">
                <h4>Repeated-alert devices</h4>
                {analytics.repeated_alert_devices.length === 0 ? (
                  <p className="analytics-empty">No repeated alerts.</p>
                ) : (
                  <div className="table-scroll">
                    <table className="analytics-table">
                      <caption className="visually-hidden">
                        Devices with multiple alerts
                      </caption>
                      <thead>
                        <tr>
                          <th scope="col">Device</th>
                          <th scope="col">Alert count</th>
                        </tr>
                      </thead>
                      <tbody>
                        {analytics.repeated_alert_devices.map((device) => (
                          <tr key={device.device_id}>
                            <td>
                              <strong>{device.device_name}</strong>
                              <small>{device.device_id}</small>
                            </td>
                            <td>{device.alert_count}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>

              <div className="alert-analytics-block">
                <h4>Latest alerts by device</h4>
                {analytics.latest_alerts.length === 0 ? (
                  <p className="analytics-empty">No alert records yet.</p>
                ) : (
                  <ul className="latest-alert-list">
                    {analytics.latest_alerts.map((alert) => (
                      <li className="latest-alert" key={alert.id}>
                        <span className="latest-alert__marker" aria-hidden="true" />
                        <div>
                          <strong>
                            {alert.device_name ?? alert.device_id}
                          </strong>
                          <p>{alert.message}</p>
                          <time dateTime={alert.timestamp}>
                            {new Date(alert.timestamp).toLocaleString()}
                          </time>
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </article>
          </div>
        )}
      </section>

      <section
        className="inventory-panel"
        aria-labelledby="inventory-title"
        aria-busy={isLoading}
      >
        <div className="inventory-heading">
          <div>
            <p className="eyebrow">ASSET DIRECTORY</p>
            <h2 id="inventory-title">Device inventory</h2>
          </div>
          <span className="record-count">
            {devices === null
              ? 'Loading'
              : `${devices.length} ${devices.length === 1 ? 'result' : 'results'}`}
          </span>
        </div>

        <div className="filter-toolbar">
          <label className="form-field filter-search">
            <span>Search devices</span>
            <input
              type="search"
              aria-label="Search devices"
              placeholder="Search name, ID, or IP"
              value={search}
              onChange={(event) => {
                beginReload()
                setSearch(event.currentTarget.value)
              }}
            />
          </label>
          <label className="form-field filter-select">
            <span>Status</span>
            <select
              aria-label="Status filter"
              value={statusFilter}
              onChange={(event) => {
                const value = event.currentTarget.value
                if (
                  value !== statusFilter &&
                  (value === 'all' || value === 'online' || value === 'offline')
                ) {
                  beginReload()
                  setStatusFilter(value)
                }
              }}
            >
              <option value="all">All statuses</option>
              <option value="online">Online</option>
              <option value="offline">Offline</option>
            </select>
          </label>
          <label className="form-field filter-select">
            <span>Device type</span>
            <select
              aria-label="Device type filter"
              value={deviceTypeFilter}
              onChange={(event) => {
                const value = event.currentTarget.value
                if (
                  value === 'all' ||
                  value === 'router' ||
                  value === 'switch' ||
                  value === 'server'
                ) {
                  if (value !== deviceTypeFilter) beginReload()
                  setDeviceTypeFilter(value)
                }
              }}
            >
              <option value="all">All types</option>
              <option value="router">Router</option>
              <option value="switch">Switch</option>
              <option value="server">Server</option>
            </select>
          </label>
          <button
            className="button button--quiet clear-filters"
            type="button"
            onClick={clearFilters}
            disabled={!hasFilters}
          >
            Clear Filters
          </button>
        </div>

        {error !== null && (
          <div className="state-message state-message--error" role="alert">
            <strong>Unable to load the device inventory.</strong>
            <span>{error}</span>
          </div>
        )}

        {isLoading && devices !== null && error === null && (
          <div className="loading-inline" role="status">
            Updating inventory...
          </div>
        )}

        {devices === null && isLoading && error === null && (
          <div className="state-message" role="status" aria-live="polite">
            <span className="loading-spinner" aria-hidden="true" />
            Loading network inventory...
          </div>
        )}

        {devices !== null &&
          devices.length === 0 &&
          !isLoading &&
          error === null && (
            <div className="state-message" role="status">
              {hasFilters
                ? 'No devices match your search and filters.'
                : 'No devices are registered yet.'}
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
          <span>Filtered by the NetPulse FastAPI service.</span>
          <span>Summary cards always show the full inventory.</span>
        </footer>
      </section>

      <footer className="page-footer">
        <span>NetPulse Network Monitoring</span>
        <span>Device management dashboard</span>
      </footer>
    </main>
  )
}

export default App
