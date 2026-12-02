# NetPulse - Structured Logging and Request Tracing

This independent iteration preserves the database-backed API from Hands-on 3 and
adds JSON structured logs, request correlation, and sensitive-field redaction.
SQLite data is stored in `netpulse.db` in the project working directory. Tests use
temporary SQLite files.

Run the app from this project directory with the workspace's shared virtual
environment:

```bash
../../.venv/bin/uvicorn app.main:app --reload
```

The Swagger UI is available at `http://127.0.0.1:8000/docs`. Run the test suite with:

```bash
../../.venv/bin/python -m pytest -q
```

## Request tracing and logs

Every response includes `X-Request-ID`. A supplied ID is accepted only when it
matches `[A-Za-z0-9_-]{1,64}`; missing or invalid values are replaced with a
32-character UUID hex value. The same ID is bound to structured log events for
the request and returned in the response header.

Logs are JSON written to standard error. Each record includes an event name,
severity, UTC timestamp, and—during a request—the request ID. The app records
registration requested/created, status transitions, offline alert creation,
domain errors, unexpected request failures, and one request-completion event.
Completion records use the route template when available and otherwise the path
without its query string.

`request_id` correlates all events for one HTTP request; `device_id` identifies
the network device involved. INFO is used for successful workflow and completion
events, WARNING for handled 404/409 domain errors, and ERROR for unexpected
failures.

Fields named `password`, `token`, `api_key`, `authorization`, or `secret` are
redacted. Device IDs are logged only when they match the safe identifier pattern;
otherwise their log value is masked. Request bodies, query strings, raw request
headers, and exception messages are not logged. Unexpected errors include their
type and stack frame locations, while the client receives a generic 500 response.
Redaction is a last-resort safety net; developers must still avoid logging whole
bodies, personal data, or nested sensitive structures.

Database-backed handlers remain synchronous so SQLAlchemy calls do not block
the async event loop. The simulated probe remains async and performs its database
lookup synchronously before its simulated wait, as in the earlier iteration.
