# NetPulse - Advanced SQLite Analytics (Hands-on 7)

This independent H7 project starts from the H6 SQLite API and dashboard
snapshot. It uses the workspace's single Python virtual environment and a
project-specific, ignored `netpulse.db`. The analytics endpoint is read-only;
it does not change device or alert rows.

## Run and validate

Run commands from this project directory:

```bash
../../.venv/bin/python -m pytest -q
../../.venv/bin/uvicorn app.main:app --reload
```

Swagger is at `http://127.0.0.1:8000/docs`. In another terminal:

```bash
cd frontend
npm ci
npm run build
npm run dev
```

The React dashboard keeps H6 registration, filters, and inventory. Device and
alert analytics are loaded from `GET /analytics/devices`; successful
registration refreshes both the inventory and the analytics.

## SQLite schema and analytics

The inspected schema has `devices(device_id, name, device_type, ip_address,
status)` and `alerts(id, device_id, message, timestamp)`. `alerts.device_id`
does not have a declared foreign key or ORM relationship, so the repository
joins explicitly on `device_id`. A left outer join includes devices with zero
alerts; an inner join with `GROUP BY` and `HAVING COUNT(*) > 1` identifies
repeat-alert devices. Conditional aggregates count device statuses and grouped
queries report each supported type. A `row_number()` subquery ranks alerts by
timestamp and ID and returns each device's latest alert.

`EXPLAIN QUERY PLAN` initially showed full scans and a temporary B-tree for
alert grouping. The composite `ix_alerts_device_timestamp` index supports
device grouping and latest-alert ranking. Startup creates that index
idempotently for the existing H6 database as well as a fresh database.

On the seeded database, the repeated-alert plan scans devices and searches
alerts with the covering `ix_alerts_device_timestamp` index; SQLite still uses
a temporary B-tree for the final ordering. The latest-alert ranking scans
alerts through the same index and uses a temporary sort for the remaining
ordering work.

## Verified analytics response

The populated database returns 18 devices (14 online, 4 offline) and five
alerts. Each supported device type is present in the grouped counts:

```json
{
  "total_devices": 18,
  "online_devices": 14,
  "offline_devices": 4,
  "devices_by_type": [
    {"device_type": "router", "online_count": 5, "offline_count": 2, "total_count": 7},
    {"device_type": "switch", "online_count": 5, "offline_count": 1, "total_count": 6},
    {"device_type": "server", "online_count": 4, "offline_count": 1, "total_count": 5}
  ],
  "total_alerts": 5,
  "repeated_alert_devices": [
    {"device_id": "RTR-401", "device_name": "Branch Router", "alert_count": 3}
  ]
}
```

`alerts_by_device` also includes zero-alert devices, while `latest_alerts`
contains the newest alert per device that has an alert. An empty database
returns zero totals and empty alert lists.

## Demo alert data and recovery

Before any H7 write, the original project snapshot was backed up to
`backups/netpulse-before-demo-alerts.sqlite`. Create another backup before a
new demonstration with:

```bash
../../.venv/bin/python -m scripts.backup_database backups/netpulse-before-demo-alerts-second.sqlite
```

The backup script refuses to overwrite an existing file. Demo seeding is
idempotent and only appends four `[DEMO-H7]` alerts that reference existing
devices:

```bash
../../.venv/bin/python -m scripts.seed_demo_alerts
../../.venv/bin/python -m scripts.seed_demo_alerts
```

Remove only H7 demo alerts, without touching devices or pre-existing alerts:

```bash
../../.venv/bin/python -m scripts.cleanup_demo_alerts
```

The analytics API returns overall device totals, grouped device-type/status
counts, total and per-device alert counts, repeated-alert devices, and each
device's latest alert. Empty devices and alerts return zero counts and empty
alert lists.

## Verification and screenshots

The demo seed ran twice and returned the same alert IDs, `[2, 3, 4, 5]`,
without duplicating rows. The pre-demo snapshot is
`backups/netpulse-before-demo-alerts.sqlite`; the working database retains its
original alert plus the four demo alerts. The final database integrity check
passed, with 18 devices and five alerts.

Backend verification: `42 passed` with one Starlette/httpx deprecation
warning from the installed test client. Frontend verification: `npm run build`
and `npm run lint` both passed.

The 38 screenshots include the desktop and mobile dashboard, analytics/API
routes, every status/type filter pairing, search and pagination examples,
parameter validation errors, request-ID behavior, and POST/PATCH success and
error responses. No temporary Swagger-created devices remain.

Screenshots are stored in
[`../../screenshots/hands_on_07_advanced_sqlite`](../../screenshots/hands_on_07_advanced_sqlite).
