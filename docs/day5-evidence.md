# NetPulse Hands-on 5 evidence

## Backend verification

- The existing create schema requires a caller-supplied `device_id`; the seed script uses deterministic IDs such as `DEMO-RTR-001` and preserves all existing rows.
- First seed run: `inserted=15, skipped=0`.
- Second seed run: `inserted=0, skipped=15`.
- Existing tests plus new pagination and seed idempotency tests: **22 passed** (`venv/bin/python -m pytest -q`).
- Live `GET /devices` returned 18 records (15 new samples plus 3 existing records).
- Live summary: 18 total, 12 online, 6 offline.
- Live filters: `status=offline` returned 6; `device_type=router` returned 7; `search=Cisco` returned 2.
- Live `limit=5&offset=5` returned 5 records. `limit=0`, `limit=101`, and `offset=-1` returned 422.
- The React dashboard fetches `/devices` through the Vite proxy at `http://127.0.0.1:5173`; the proxy returned HTTP 200 and all 18 records.
- `npm run build` succeeded with Node.js 24.23.0, TypeScript, and Vite 7.3.8.
- `netpulse.db` was not reset; demo script skips rows by name, IP, or deterministic demo ID.

The summary cards show 18 total, 12 online, and 6 offline devices. Device IDs remain strings and include the existing custom IDs as well as seeded IDs.

## Screenshots

![Existing NetPulse FastAPI endpoints in Swagger](screenshots/day5-swagger.png)

![Live Cisco search results from GET devices](screenshots/day5-filtered-devices.png)

![NetPulse React dashboard populated from FastAPI and SQLite](screenshots/day5-dashboard.png)
