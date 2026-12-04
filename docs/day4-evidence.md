# NetPulse Hands-on 4 evidence

## Runtime checks

- Day 3 baseline before logging changes: **14 tests passed**.
- Final suite: `venv/bin/python -m pytest -q` — **20 passed**.
- Started using `venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`.
- Used fresh persistent device `RTR-401`; existing SQLite records were left intact.
- Registration returned `201` and echoed `X-Request-ID: lab-trace-register`.
- Offline status update returned `200` and echoed `X-Request-ID: lab-trace-401`.
- Repeated offline update returned `200`; `GET /alerts` showed one `RTR-401` alert.
- Unknown device returned `404` and echoed `X-Request-ID: lab-trace-404`.
- Summary and simulated probe continued to return `200`.

## Correlated application events

For the PATCH request, all three application JSON records carried `request_id=lab-trace-401`:

```json
{"device_id":"RTR-401","event":"offline_alert_created","request_id":"lab-trace-401","level":"info","timestamp":"2026-12-04T03:51:37.958243Z"}
{"device_id":"RTR-401","previous_status":"online","status":"offline","event":"device_status_changed","request_id":"lab-trace-401","level":"info","timestamp":"2026-12-04T03:51:37.958309Z"}
{"method":"PATCH","path":"/devices/{device_id}/status","status_code":200,"duration_ms":4.125,"event":"request_completed","request_id":"lab-trace-401","level":"info","timestamp":"2026-12-04T03:51:37.959316Z"}
```

The handled missing-device request produced one `device_not_found` WARNING and a `request_completed` record with status 404, both using `lab-trace-404`. Unsafe header values are replaced by a generated UUID. The redaction test logs only fake data and verifies `DEMO-DO-NOT-USE` is absent from the rendered JSON.

## Screenshots

![Hands-on 4 Swagger route overview](screenshots/day3-swagger.png)

![Response header and JSON events sharing lab-trace-401](screenshots/day4-request-trace.png)

![Live alert response with the RTR-401 alert](screenshots/day4-alerts.png)

These screenshots contain no credentials or personal data. The app's local `netpulse.db` remains ignored by Git.
