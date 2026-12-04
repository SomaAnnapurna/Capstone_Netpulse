# NetPulse Hands-on 6 evidence

## Implementation and verification

- Created and pushed `feature/day6-react-device-management` before implementation.
- Kept the existing FastAPI, SQLite database, Vite proxy, and dashboard. No backend endpoint or database reset was needed.
- The registration dialog follows the existing `POST /devices` schema: required device ID, name, type (`router`, `switch`, or `server`), and IPv4 address. It handles validation and API errors; successful registration refreshes the inventory and full-inventory counts.
- Search, status, and device type filters are sent to `GET /devices` and can be combined. Clearing filters restores the full inventory. Empty, loading, and request error states are shown.
- API registration check: `POST /devices` returned **201** for `DAY6-RTR-001` (`Chennai-Edge-Router-Day6`, router, `192.168.80.10`); a subsequent GET confirmed persistence. The existing rows were preserved.
- Live counts after registration: **19 total, 13 online, 6 offline**.
- Live filter checks: `search=Chennai` returned 1; `status=offline` returned 6; `device_type=router` returned 8; combined `search=Chennai&status=online&device_type=router` returned 1; a nonmatching search returned 0.
- Error response checks: `GET /devices?limit=101` returned **422** with a validation detail; `GET /devices/NO-SUCH-DEVICE` returned **404** with a not-found detail.
- Backend tests: **22 passed** (`venv/bin/python -m pytest tests/ -q`). Frontend `npm run build` succeeded with Node.js 24.23.0 and Vite 7.3.8.

## Screenshots

![React dashboard with 19 devices, summary counts, and newly registered device](screenshots/day6-dashboard.png)

![GET devices response showing the registered device](screenshots/day6-registration-api.png)

![GET devices response for combined search, status, and device type filters](screenshots/day6-combined-filters.png)

![FastAPI 422 validation response for a limit above 100](screenshots/day6-error-validation-422.png)

![FastAPI 404 response for a missing device](screenshots/day6-error-missing-device-404.png)
