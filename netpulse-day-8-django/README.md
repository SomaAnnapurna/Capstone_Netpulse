# NetPulse Django Fundamentals & Admin

An independent Django implementation of the NetPulse device-monitoring scenario. It has its own project, app, migrations, and SQLite database. It does not use the earlier FastAPI/React source or `netpulse.db`.

## Setup

From this `netpulse-day-8-django/` directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py makemigrations devices
python manage.py migrate
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
python manage.py test devices
```

On macOS/Linux, activate with `source .venv/bin/activate`.

The available interpreter in this workspace is Python 3.9.6, so this lab pins Django 4.2.30. The [Django compatibility table](https://docs.djangoproject.com/en/6.0/faq/install/) lists Django 4.2 as the final series supporting Python 3.9; that series is now out of security support. This pin is for the local learning exercise only. For a new maintained environment, use a currently supported Python and Django pair.

## Run locally

Create an administrator interactively; use your own credentials and do not commit them:

```bash
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8085
```

Visit `http://127.0.0.1:8085/`, `/devices/`, and `/admin/`. The Add Device links use Django URL reversing and open the built-in Admin creation form.

## Seed the practice inventory

```bash
python manage.py seed_devices
python manage.py seed_devices
```

The command uses `get_or_create(device_id=..., defaults=...)`; repeated runs do not duplicate rows or overwrite learner edits. On an empty database the first run creates 15 devices (5 routers, 5 switches, 5 servers), with 11 online, 4 offline, and 5 locations. The second run creates 0 and reports 15 existing.

## Django concepts

- **Project** (`netpulse_django/`) configures settings, installed apps, and root URL routing.
- **App** (`devices/`) owns the Device model, Admin registration, views, routes, templates, tests, and seed command.
- **ORM** translates `Device.objects.filter(...)`, `count()`, and `values(...).distinct()` operations into SQLite queries.
- **MTV request flow:** browser → URL route → view → model/ORM → SQLite → template → browser.

The dashboard shows database-derived device, online, offline, and distinct-location totals. The inventory page supports combined server-side search by ID/name/IP/location and type/status filters. No frontend framework or REST API is used.

## Evidence

Day 8 tests, seed output, admin and dashboard screenshots are collected in [Day 8 evidence](docs/day8-evidence.md).
