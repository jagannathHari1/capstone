# NetPulse - React Device Management

This independent Hands-on 6 project starts from the Hands-on 5 SQLite API and
dashboard snapshot. The backend preserves registration, validation, structured
logging, request IDs, search, filters, pagination, and seeded records. The React
dashboard adds device registration plus backend-driven search and filters; it
does not add pagination controls or status editing.

The project uses the workspace's single Python virtual environment. Its local
SQLite database is project-specific and ignored by Git.

## Backend

Run commands from this project directory:

```bash
../../.venv/bin/python -m pytest -q
../../.venv/bin/uvicorn app.main:app --reload
```

Open Swagger at `http://127.0.0.1:8000/docs`. `POST /devices` requires
`device_id`, `name`, `device_type`, and `ip_address`; status defaults to
`online`. Device types are `router`, `switch`, and `server`. IP addresses must
be IPv4, and duplicate IDs return HTTP 409.

`GET /devices` supports `search`, `status`, `device_type`, `limit`, and
`offset`. Search is handled by the API across device IDs, names, and IP
addresses. Existing pagination remains available to API clients.

## React dashboard

Start FastAPI first. In a second terminal:

```bash
cd frontend
npm install
npm run build
npm run dev
```

The dashboard submits registrations to `POST /devices`, then reloads the
filtered inventory and full-inventory summary. Search, status, and device-type
controls are sent as query parameters to `GET /devices`; the summary cards use
`GET /devices/summary` and do not change when the table is filtered.

Screenshots are stored in
[`../../screenshots/hands_on_06_device_management`](../../screenshots/hands_on_06_device_management).
