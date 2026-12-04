# NetPulse Hands-on 7 evidence

## Analytics and SQL

- The new read-only endpoint is `GET /analytics/devices`. It reports device totals and per-type counts, alert totals, alert counts by device (including zero-alert devices), repeated-alert devices, and the five latest alerts.
- The endpoint uses the existing SQLite tables and columns: `devices(device_id, name, device_type, status)` and `alerts(id, device_id, message, timestamp)`. The existing schema has no declared foreign key or ORM relationship, so joins match the shared `device_id` columns directly.
- SQLAlchemy queries use conditional aggregates, `GROUP BY`, an `INNER JOIN` with `HAVING COUNT(...) > 1` for repeat-alert devices, a `LEFT OUTER JOIN` for devices with no alerts, and a top-five latest-alert subquery. Both `AND`/`OR` conditions are used for the status/type aggregates.
- Live API result: **19 devices** (13 online, 6 offline), **6 alerts**, one repeated-alert device (`RTR-301`, 3 alerts). The three type groups are router 8 (4 online / 4 offline), server 5 (4 / 1), and switch 6 (5 / 1).
- Query plan inspection: grouped device counts scan the 19-row device table and use a temporary B-tree for grouping; joins use the devices primary-key index and SQLite creates an automatic covering index for the alert `device_id` join; the latest-alert subquery scans and sorts the 6 alert rows. No permanent index was added: at this dataset size the scan/sort cost is negligible, and `create_all` would not migrate the existing database.

## Demo alerts, backup, and cleanup

- Before any alert inserts, the existing database was backed up to the local, Git-ignored file `local_backups/netpulse-day7-before-demo-alerts.db`. It contains the prior 19 devices and 2 alerts; `netpulse.db` is never included in commits or the source ZIP.
- First `venv/bin/python scripts/seed_demo_alerts.py`: **inserted=4, skipped=0**. Second run: **inserted=0, skipped=4**. Four rows carry unique `DEMO-HO7-ALERT-*` markers; existing alerts and all device rows were preserved.
- Cleanup is scoped to those marker strings. `venv/bin/python scripts/cleanup_demo_alerts.py` previews the count; append `--apply` only when you want to remove the four demo rows. To restore the exact pre-seed DB snapshot, copy `local_backups/netpulse-day7-before-demo-alerts.db` over `netpulse.db`.
- SQLite `PRAGMA integrity_check` returned `ok` after seeding.

## Validation

- `venv/bin/python -m pytest -q`: **25 passed**.
- `cd frontend && npm run build`: succeeded with Node.js 24.23.0, TypeScript, and Vite 7.3.8 (31 modules transformed).
- `git diff --check`: passed.

## Screenshots

![NetPulse dashboard showing device distribution and alert analytics](screenshots/day7-dashboard.png)

![Live GET analytics devices JSON response](screenshots/day7-analytics-api.png)

![Seed repeatability, pytest, build, and SQLite integrity verification output](screenshots/day7-verification-output.png)
