# NetPulse - Network Monitoring Architecture

This project is a layered FastAPI application with in-memory device and alert storage.
Run it from the workspace root with:

```bash
.venv/bin/uvicorn projects.hands_on_01_architecture.app.main:app --reload
```

The API documentation is available at `http://127.0.0.1:8000/docs`. Data is reset when
the application process restarts.

Routes translate HTTP requests and domain errors, `DeviceService` owns registration and
status-transition rules, `InMemoryDeviceRepository` owns device and alert storage, and
`events.py` records the UTC alert on an online-to-offline transition. The service depends
on the repository interface used by this implementation, so a later storage adapter can
replace it without moving business rules into the routes. FastAPI builds `/openapi.json`
from the route declarations and Pydantic request/response models.

Run the focused checks from the workspace root with:

```bash
.venv/bin/python -m pytest -q projects/hands_on_01_architecture/tests
```
