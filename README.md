# Netpulse Device API

A small FastAPI modular monolith with route, service, repository, and event layers. Device and alert data is stored in memory and resets when the application restarts.

## Start

```bash
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`; interactive documentation is at `/docs` and its OpenAPI schema is at `/openapi.json`.

## Swagger UI screenshots

The overview shows all six API operations in Swagger UI.

![NetPulse Swagger UI showing the six API operations](docs/screenshots/swagger-ui.png)

All GET, POST, and PATCH operations are expanded below, showing their request details and documented responses.

![NetPulse Swagger UI with all six API operations expanded](docs/screenshots/swagger-expanded.png)

FastAPI builds `/openapi.json` from the registered route definitions, request and response models, and response metadata. Swagger UI at `/docs` renders that schema, including field constraints, examples, and documented status codes.

## API endpoints

- `POST /devices` registers a device (`201`, or `409` for a duplicate ID).
- `GET /devices` lists devices.
- `GET /devices/{device_id}` returns one device (`404` if missing).
- `PATCH /devices/{device_id}/status` updates status (`404` if missing).
- `GET /alerts` lists recorded offline alerts.
- `GET /health` returns `{"status":"ok"}`.

## Swagger walkthrough

Start with a fresh server process so its in-memory collections are empty. In `/docs`:

1. Use `POST /devices` with the example body (`RTR-101`, `Branch Router`, `router`, `192.168.10.1`, `online`). Expect `201`.
2. Use `PATCH /devices/RTR-101/status` with `{"status":"offline"}`. Expect `200` and an offline device response.
3. Repeat the same PATCH, then call `GET /alerts`. It should still contain exactly one alert for `RTR-101`.
4. Try registering `RTR-101` again. Expect `409`. A missing device on GET or PATCH returns `404`.

The in-memory device and alert collections clear when the server process restarts. Run the service tests with `python -m pytest -q`.

## Layers

- Routes handle HTTP requests, response models, and HTTP error translation.
- The service enforces device registration and status-transition rules.
- The repository owns in-memory device and alert collections. It can later be replaced with a database-backed repository without moving business rules into routes.
- The event function records an alert when an existing device transitions from online to offline.

These layers are modules in one deployable application (a modular monolith). Routes, service rules, repository storage, and event handling remain separated in code, while the API runs as one FastAPI process. A future database-backed repository can implement the same methods without moving business rules into the routes or service.
