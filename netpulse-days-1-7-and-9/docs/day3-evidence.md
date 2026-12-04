# NetPulse Hands-on 3 evidence

## Runtime and verification

- Installed SQLAlchemy `2.0.58`; FastAPI `0.128.8` satisfies the `fastapi>=0.121` requirement.
- Started the app with `venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`.
- Ran the Swagger workflow with `RTR-301` and `SW-302` to keep the Day 2 sample records untouched.
- Restarted Uvicorn and confirmed both devices, summary totals, alert, and probe remained available.
- `venv/bin/python -m pytest -q`: **14 passed**.
- `venv/bin/python -m examples.sqlite_crud_demo`: demonstrated Create, Read, Update and Delete using a temporary SQLite file.
- `git check-ignore` confirmed `netpulse.db` and Python bytecode are ignored.

## API results

| Request | Result |
| --- | --- |
| Create `RTR-301` and `SW-302` | Both returned `201` |
| Initial summary | 2 total, 2 online, 0 offline, types `router` and `switch` |
| Take `RTR-301` offline; repeat the update | `200` both times; one alert only |
| Probe `RTR-301` | `200`, `reachable=true`, `simulated=true`; saved status stayed offline |
| Duplicate device / missing device | `409` / `404` |
| After Uvicorn restart | Both devices and the alert persisted; summary was 2 total, 1 online, 1 offline |

## Screenshots

![Day 3 Swagger endpoints](screenshots/day3-swagger.png)

![Two devices loaded from SQLite after Uvicorn restart](screenshots/day3-persisted-devices.png)

![Offline alert loaded from SQLite after Uvicorn restart](screenshots/day3-persisted-alerts.png)

The normal `netpulse.db` is a local ignored file and is not part of the submission.
