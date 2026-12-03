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

## API walkthrough

The Swagger walkthrough uses two in-memory devices (`RTR-101` router and `SW-102` switch). Expected results are:

- Initial summary: 2 total, 2 online, 0 offline, types `router` and `switch`.
- After taking `RTR-101` offline: 1 online and 1 offline.
- Repeating the offline update leaves exactly one alert.
- The probe returns `reachable: true` and `simulated: true` without changing status or alerts.
- Duplicate device registration returns 409; an unknown device returns 404; invalid request data returns 422.

The application stores devices and alerts in process memory, so restarting Uvicorn resets the walkthrough state.

## Screenshots

The repository's existing `swagger-ui.png` and `swagger-expanded.png` depict the original Hands-on 1 endpoints. Capture refreshed `/docs` and response screenshots after opening the app in a browser to show the new summary and probe operations and the two-device walkthrough.
