# NetPulse Hands-on 8 — Django evidence

## Independent workspace

- Django project and `devices` app are self-contained under `netpulse-day-8-django/`; the project's `db.sqlite3` is separate from the FastAPI `netpulse.db` and is excluded from Git.
- Model fields: unique 20-character `device_id`, name, router/switch/server type, IP address, online/offline status defaulting online, location, and auto-created timestamp.
- Django Admin registers Device with ID/name/type/IP/status/location columns, search by ID/name/IP, filters by type/status, and ID ordering. Dashboard and inventory Add Device links reverse to the Admin create route.
- Admin sign-in is shown below. No superuser was created or password committed; run `python manage.py createsuperuser` interactively in `netpulse-day-8-django/` using your own credentials to open the authenticated Admin CRUD screens.

## Dashboard, inventory, and ORM

- Dashboard figures come from Django ORM queries, not constants. The seeded workspace shows **15 devices, 11 online, 4 offline, and 5 distinct locations**.
- `/devices/` displays ID, name, type, IP, status, location, and created date. Search filters on ID/name/IP/location; status and type filters combine and can be cleared.
- Seeded ORM checks: all/count **15**, online **11**, router **5**, Chennai **3**, and `device_name__icontains="server"` **5**. ORM filters translate to SQL `WHERE`; counts use SQL `COUNT`; unique locations use `SELECT DISTINCT`.
- MTV flow: browser → URL route → view → model/ORM → SQLite → template → browser. `netpulse_django/` is the project configuration; `devices/` is the app that owns this workflow.

## Seed and verification results

- First seed run: **created=15, existing=0, current_total=15**.
- Second seed run: **created=0, existing=15, current_total=15**. `get_or_create` prevents duplicates and preserves any existing device row with a matching ID.
- `python manage.py check`: no issues. `makemigrations --check --dry-run`: no changes. `showmigrations devices`: `0001_initial` applied.
- `python manage.py test devices`: **13 tests passed**, including model defaults/uniqueness/string output, Admin registration and authenticated add-form access, dashboard totals, inventory search and combined filters, empty state, seed distribution, idempotency, and preservation of an existing learner record.

## Screenshots

![Django dashboard with 15 devices, 11 online, 4 offline, and 5 locations](screenshots/day8-dashboard.png)

![Django inventory filtered to online Chennai routers](screenshots/day8-filtered-inventory.png)

![Django Admin sign-in page](screenshots/day8-admin-entry.png)

![Seed, migration, test, and ORM command results](screenshots/day8-verification-output.png)
