# NetPulse Hands-on 2 evidence

## Automated checks

Run these from the project root with the project virtual environment:

```text
venv/bin/python -m pytest -q
9 passed in 0.31s

venv/bin/python -m examples.async_probe_demo
Sequential elapsed: 0.605 seconds
Concurrent elapsed: 0.202 seconds
```

Both demo runs returned simulated reachable results for `RTR-101`, `SW-102`, and `SRV-103`.

## API walkthrough results

Ran against the live Uvicorn server using `RTR-101` (router) and `SW-102` (switch):

| Request | Result |
| --- | --- |
| Create each device | `201` for both |
| Initial `GET /devices/summary` | `total_devices=2`, `online_count=2`, `offline_count=0`, types `router`, `switch` |
| `PATCH /devices/RTR-101/status` to offline | `200`, status `offline` |
| Repeat the same offline PATCH | `200`; alert list still contains exactly one alert |
| `GET /devices/RTR-101/probe` | `200`, `reachable=true`, `simulated=true` |
| Read device after probe | Still `offline` |
| Duplicate `RTR-101` registration | `409` |
| `GET /devices/UNKNOWN` | `404` |

The live summary, alert and probe response screenshots are below. The overview screenshot shows the new summary and probe operations in Swagger UI.

![Swagger UI with the Hands-on 2 summary and probe endpoints](screenshots/swagger-hands-on-2.png)

![Live device summary response](screenshots/device-summary.png)

![Live alert list response showing one alert](screenshots/device-alerts.png)

![Live simulated probe response](screenshots/device-probe.png)

The application stores devices and alerts in process memory, so restarting Uvicorn resets the walkthrough state.

## Screenshots

The original `swagger-ui.png` and `swagger-expanded.png` are retained as Hands-on 1 evidence. The new Hands-on 2 screenshots above were captured from the running app and live response routes.
