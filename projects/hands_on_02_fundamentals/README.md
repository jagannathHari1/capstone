# NetPulse - Python Backend Fundamentals

This standalone iteration preserves the Hands-on 1 routes and adds a repository
protocol, collection summary, centralized domain-error handling, and a simulated
asynchronous probe. It does not contact real devices or persist data.

```bash
cd projects/hands_on_02_fundamentals
../../.venv/bin/uvicorn app.main:app --reload
```

The API documentation is available at `http://127.0.0.1:8000/docs`. Data is reset when
the application process restarts.

Routes describe the HTTP contract, `DeviceService` owns registration, summary, and
status-transition rules, `DeviceRepository` defines the storage contract, and
`InMemoryDeviceRepository` owns current device and alert storage. The offline event
records a UTC alert only on an online-to-offline transition. The probe is deterministic,
simulated, and does not change stored status or alerts.

Run the focused tests from this project directory:

```bash
../../.venv/bin/python -m pytest -q
```

Compare sequential and concurrent simulated I/O waits with:

```bash
../../.venv/bin/python -m examples.async_probe_demo
```
