# NetPulse - Database Integration and Python Runtime

This standalone iteration uses SQLAlchemy 2.x and a local SQLite database while
preserving the Hands-on 1 and 2 API contracts, repository protocol, summary, alerts,
and simulated probe. API data is stored in `netpulse.db` in the project working
directory and survives application restarts. Tests use temporary SQLite files.

```bash
cd projects/hands_on_03_sqlite
../../.venv/bin/uvicorn app.main:app --reload
```

The API documentation is available at `http://127.0.0.1:8000/docs`.

Uvicorn is the ASGI server and FastAPI is the ASGI application. ASGI supports async
endpoints such as the simulated probe, while older WSGI interfaces are synchronous.
Database-backed handlers are synchronous routes so SQLAlchemy calls run outside the
async event loop. The probe remains async; this small lab performs its device lookup
synchronously before its simulated async wait, which is not a pattern for blocking,
high-latency production database calls.

Run tests and demonstrations from this project directory:

```bash
../../.venv/bin/python -m pytest -q
../../.venv/bin/python -m examples.async_probe_demo
../../.venv/bin/python -m examples.sqlite_crud_demo
```
