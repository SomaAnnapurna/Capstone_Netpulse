# NetPulse Hands-on 5 evidence

## Backend verification

- The existing create schema requires a caller-supplied `device_id`; the seed script uses deterministic IDs such as `DEMO-RTR-001` and preserves all existing rows.
- First seed run: `inserted=15, skipped=0`.
- Second seed run: `inserted=0, skipped=15`.
- Existing tests plus new pagination and seed idempotency tests: **22 passed**.
- Live `GET /devices` returned 18 records (15 new samples plus 3 existing records).
- Live summary: 18 total, 12 online, 6 offline.
- Live filters: `status=offline` returned 6; `device_type=router` returned 7; `search=Cisco` returned 2.
- Live `limit=5&offset=5` returned 5 records. `limit=0`, `limit=101`, and `offset=-1` returned 422.
- `netpulse.db` was not reset; demo script skips rows by name, IP, or deterministic demo ID.

## Screenshots

![Existing NetPulse FastAPI endpoints in Swagger](screenshots/day5-swagger.png)

![Live Cisco search results from GET devices](screenshots/day5-filtered-devices.png)

![Device summary after seeding](screenshots/day5-summary.png)

The repository did not contain a `frontend/` directory when this work started. The React dashboard and `npm run build` remain pending the existing frontend source or authorization to scaffold one.
