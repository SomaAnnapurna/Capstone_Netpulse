# Netpulse Device API

A small FastAPI modular monolith with route, service, repository, and event layers. The current app stores devices and alerts in a local SQLite database; the earlier Day 2 in-memory repository remains available for isolated service tests.

## Workspace layout

This folder contains the shared NetPulse application for the incremental Days 1–7 and Day 9 labs. Day 8 is an independent Django project in the sibling [`netpulse-day-8-django/`](../netpulse-day-8-django/), with its own setup guide at [`netpulse-day-8-django/README.md`](../netpulse-day-8-django/README.md). Day-by-day results and evidence are in the separate files under [`docs/`](docs/).

## Start

```bash
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`; interactive documentation is at `/docs` and its OpenAPI schema is at `/openapi.json`.

## Day 2 additions

- `GET /devices/summary` reports device totals, online/offline counts, and sorted unique device types.
- `GET /devices/{device_id}/probe` runs a deterministic asynchronous simulation. It does not contact a router, update device status, or create alerts.
- Duplicate device IDs return `409`; missing devices return `404`; invalid request data continues to return `422`.
- The service depends on the `DeviceRepository` protocol; both in-memory and SQLite repositories implement it.

## Day 3: SQLite persistence and Python runtime

The app now stores devices and alerts in `netpulse.db`, which is created in the project root on startup and ignored by Git. Request-scoped SQLAlchemy sessions commit once on success and roll back on failure; status changes and their offline alerts share one transaction. Tests use temporary SQLite databases, and `python -m examples.sqlite_crud_demo` demonstrates Create, Read, Update and Delete without touching the app database.

Uvicorn is the ASGI server that runs the FastAPI ASGI application. ASGI supports async routes such as the simulated probe, while WSGI is the older synchronous server/application interface. The probe route awaits its simulated delay but performs its small synchronous SQLAlchemy existence lookup on the event loop; a production async service should move database access to a synchronous route/thread pool or use an async database driver.

Day 3 run results and screenshots are collected in [Day 3 evidence](docs/day3-evidence.md).

## Day 4: structured logging and request tracing

Run NetPulse with `python -m uvicorn app.main:app --reload`. Application events are single-line JSON records with fields such as `event`, `level`, `timestamp`, `request_id`, `device_id`, `status_code`, and `duration_ms`. `request_id` identifies one HTTP request across middleware, route and service events; `device_id` identifies the NetPulse record involved in the operation.

INFO records describe successful device workflows and request completion. WARNING records describe handled duplicate or missing-device errors. Unexpected exceptions are logged at ERROR with a stack trace while the caller receives a generic 500 response. Do not log request bodies, credentials, personal data, or raw exception messages. A final processor masks the exact fields `password`, `token`, `api_key`, `authorization`, and `secret` as a backstop; it does not recursively inspect nested objects, so avoid logging them.

The existing probe remains async, while its SQLAlchemy lookup is synchronous and runs on the event loop. This is a small-lab trade-off; a production service should move database access to a synchronous route/thread pool or use an async driver.

Day 4 request traces, test results, and screenshots are in [Day 4 evidence](docs/day4-evidence.md).

## Day 5: device list and dashboard data

`GET /devices` supports `status`, `device_type`, `search`, `limit` (1–100), and `offset` (0 or greater). Results sort by device ID before pagination. With no pagination parameters it returns all matches; an offset without a limit uses `DEFAULT_PAGE_SIZE`.

Run `python scripts/seed_devices.py` to add the 15 stable Day 5 sample devices. The script skips matching names, IP addresses, or its deterministic demo IDs and never updates or deletes existing records. It reports inserted and skipped counts.

Day 5 backend verification and screenshots are in [Day 5 evidence](docs/day5-evidence.md).

The `frontend/` Vite app fetches `/devices` through its development proxy and shows inventory counts and a device table. From the project root, run the API in one terminal; in another, run `cd frontend`, `npm install`, `npm run build`, and `npm run dev`.

## Day 7: SQLite analytics

`GET /analytics/devices` returns device totals, grouped status counts, alert totals by device, repeat-alert devices, and the five latest alerts. The dashboard reads this endpoint for its device distribution and alert analytics panels. See [Day 7 evidence, query-plan notes, and screenshots](docs/day7-evidence.md). The demo alert seed and marker-scoped cleanup are `scripts/seed_demo_alerts.py` and `scripts/cleanup_demo_alerts.py`.

## Day 9: authentication and secure coding

Day 9 continues this FastAPI + React workspace. Day 8 is an independent Django app in the sibling `netpulse-day-8-django/` folder and is not part of this project.

Copy `.env.example` to `.env`, set a random `JWT_SECRET_KEY` with at least 32 bytes, and choose local `DEMO_ADMIN_PASSWORD` and `DEMO_VIEWER_PASSWORD` values of at least 12 characters. Generate a signing secret locally with `python -c "import secrets; print(secrets.token_urlsafe(48))"`; do not paste passwords or secrets into chat, screenshots, or GitHub. `.env` is ignored by Git.

Run `python -m scripts.seed_users` twice. The first run creates the missing `netpulse-admin` and `netpulse-viewer` accounts, and later runs skip existing accounts without changing their passwords. Start FastAPI with `python -m uvicorn app.main:app --reload --port 8000`, then start React from `frontend/` with `npm run dev`.

`POST /auth/login` accepts a JSON username and password and returns a 30-minute HS256 access token. Send it as `Authorization: Bearer <token>` to `GET /auth/me` and the protected API. Both roles may read devices, alerts, and analytics. Only Admin may register devices or change status. `/health`, `/docs`, and login remain public. The browser keeps tokens in memory only; refreshing returns to the login screen.

See [SECURITY_ASSESSMENT.md](SECURITY_ASSESSMENT.md) for the reviewed controls and limitations, and [Day 9 evidence](docs/day9-evidence.md) for verification and screenshots.

## Day 6: React device management

The dashboard now registers devices through the existing `POST /devices` endpoint and searches/filters through `GET /devices` query parameters. Total, online, and offline summary cards continue to reflect the full inventory while the table shows matching results. See [Day 6 evidence and screenshots](docs/day6-evidence.md).

Run the sequential-versus-concurrent I/O wait demonstration from the project root:

```bash
python -m examples.async_probe_demo
```

## Swagger UI screenshots

The Hands-on 2 Swagger overview includes the summary and probe operations.

![NetPulse Swagger UI showing the summary and probe operations](docs/screenshots/swagger-hands-on-2.png)

The summary, alert and probe responses from the two-device walkthrough are captured here:

![Live device summary response](docs/screenshots/device-summary.png)
![Live alert list response](docs/screenshots/device-alerts.png)
![Live simulated probe response](docs/screenshots/device-probe.png)

All GET, POST, and PATCH operations are expanded below, showing their request details and documented responses.

![NetPulse Swagger UI with all six API operations expanded](docs/screenshots/swagger-expanded.png)

FastAPI builds `/openapi.json` from the registered route definitions, request and response models, and response metadata. Swagger UI at `/docs` renders that schema, including field constraints, examples, and documented status codes.

## API endpoints

- `POST /devices` registers a device (`201`, or `409` for a duplicate ID).
- `GET /devices` lists devices.
- `GET /devices/summary` returns fleet counts and unique device types.
- `GET /devices/{device_id}` returns one device (`404` if missing).
- `GET /devices/{device_id}/probe` returns a simulated reachability result (`404` if missing).
- `PATCH /devices/{device_id}/status` updates status (`404` if missing).
- `GET /alerts` lists recorded offline alerts.
- `GET /health` returns `{"status":"ok"}`.
- `POST /auth/login` and `GET /auth/me` provide bearer authentication and the safe current-user profile.

The device, alert, and analytics routes require an active bearer token. Device registration and status changes require the `admin` role.

## Swagger walkthrough

In `/docs`:

1. Use `POST /devices` with the example body (`RTR-101`, `Branch Router`, `router`, `192.168.10.1`, `online`). Expect `201`.
2. Use `PATCH /devices/RTR-101/status` with `{"status":"offline"}`. Expect `200` and an offline device response.
3. Repeat the same PATCH, then call `GET /alerts`. It should still contain exactly one alert for `RTR-101`.
4. Try registering `RTR-101` again. Expect `409`. A missing device on GET or PATCH returns `404`.

The Day 2 in-memory behavior reset on restart. Day 3 replaces the app's active storage with SQLite, so records remain after Uvicorn restarts. Run the tests with `python -m pytest -q`.

The Day 2 walkthrough, API results, async demo output, and test evidence are collected in [Day 2 evidence](docs/day2-evidence.md).

## Layers

- Routes handle HTTP requests, response models, and HTTP error translation.
- The service enforces device registration and status-transition rules.
- The SQLAlchemy repository owns persistent device and alert records; the in-memory repository remains useful for isolated service tests.
- The event function records an alert when an existing device transitions from online to offline.
- The repository protocol keeps the service independent of its in-memory storage implementation.

These layers are modules in one deployable application (a modular monolith). Routes, service rules, repository storage, and event handling remain separated in code, while the API runs as one FastAPI process. A future database-backed repository can implement the same methods without moving business rules into the routes or service.
