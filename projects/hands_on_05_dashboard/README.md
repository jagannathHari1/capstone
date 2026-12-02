# NetPulse - Advanced FastAPI and React Dashboard

This independent Hands-on 5 project carries forward the SQLite API and request
tracing, adds filtering and pagination to `GET /devices`, seeds the 15 specified
demo devices idempotently, and connects a React + TypeScript dashboard. It uses
the workspace's shared Python virtual environment. The local SQLite database is
project-specific and is ignored by Git; existing records are retained.

## Backend

Run commands from this project directory:

```bash
../../.venv/bin/python -m pytest -q
../../.venv/bin/python scripts/seed_devices.py
../../.venv/bin/python scripts/seed_devices.py
../../.venv/bin/uvicorn app.main:app --reload
```

The seed script adds only missing demo records, identified by their exact name
and IP address, and reports inserted/skipped counts. Device IDs use stable
`H5-DEMO-*` values; an existing ID collision is resolved without changing that
existing device.

`GET /devices` supports optional `status`, `device_type`, `search`, `limit`, and
`offset` query parameters. Results are filtered and sorted by device ID before
pagination. With neither pagination parameter, all matching records are
returned. An offset without a limit uses `DEFAULT_PAGE_SIZE` (20); limits must
be 1-100 and offsets must be non-negative.

## React dashboard

Start FastAPI first in one terminal. In a second terminal:

```bash
cd frontend
npm install
npm run build
npm run dev
```

Open the Vite URL printed in the terminal (normally `http://localhost:5173/`).
The dashboard fetches `/devices` through the Vite proxy to FastAPI and calculates
the total, online, and offline cards from the returned records. It handles
loading, empty, and error states and displays device IDs without assuming a
specific ID format.
