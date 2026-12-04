# NetPulse Hands-on 9 evidence

Day 9 continues the FastAPI + SQLite + React application from Day 7. The independent Day 8 Django project is in the sibling `../netpulse-day-8-django/` folder and was not modified.

The remote branch `feature/day9-auth-secure-coding` was created and pushed before implementation. The Day 9 changes remain uncommitted in the workspace, following the lab instruction not to commit automatically.

## Authentication and permissions

- Passwords are hashed with Argon2. Login returns an HS256 JWT that requires `sub`, `iat`, and `exp` and expires after 30 minutes.
- `GET /health`, `/docs`, and `POST /auth/login` are public. Device, alert, analytics, probe, and profile reads require an active bearer token.
- Both roles can read. Only `admin` can register devices or update status. The backend enforces this even if a client bypasses hidden controls.
- The React app fetches the safe profile after login, keeps the token in memory only, returns to login after refresh/logout, hides write controls for Viewers, and sends only same-origin API requests.
- `GET /auth/me` does not expose password hashes. Invalid credentials share one generic 401 response; expired/tampered tokens and inactive or deleted users are rejected.
- CORS is restricted to the local Vite origins. Responses include `nosniff`, `DENY`, and `strict-origin-when-cross-origin` headers.
- The simulated probe remains read-only and does not contact devices, change status, or create alerts.

## Seed and preserved data

- Before the user table was added, the existing `netpulse.db` was backed up to the ignored local file `local_backups/netpulse-day9-before-auth.db`.
- `./venv/bin/python -m scripts.seed_users`: **created=2, skipped=0, current_total=2**.
- Repeated seed: **created=0, skipped=2, current_total=2**. Existing user passwords are not overwritten.
- Demo usernames are `netpulse-admin` (admin) and `netpulse-viewer` (viewer). Their locally generated passwords and the JWT signing key are in ignored `.env`; no credentials, password hashes, or tokens are in these screenshots or GitHub.
- Live data remained at **19 devices and 6 alerts** after adding the users table.

## Verification

- `./venv/bin/python -m pytest -q`: **32 passed** (Day 7 baseline was 25; 7 focused auth/security tests were added).
- `npm run build` with Node.js 24.23.0: successful; TypeScript and Vite 7.3.8 build completed (33 modules transformed).
- `git diff --check`: passed.
- Live API: anonymous `GET /devices` = **401**; Viewer login/read = **200**; Viewer `POST /devices` = **403**; Admin login = **200**; safe `/auth/me` profile = **200**.
- Both role dashboards were opened in a browser. Admin sees registration and status controls; Viewer has read-only inventory. Refresh returns to the login page because tokens are memory-only.

## Screenshots

![NetPulse login screen](screenshots/day9-login.png)

![Admin dashboard with device inventory and write controls](screenshots/day9-admin-dashboard.png)

![Viewer dashboard with read-only inventory](screenshots/day9-viewer-dashboard.png)

## Remaining deployment limits

The lab uses local HTTP and short-lived access tokens without refresh tokens, revocation, MFA, password reset, HTTPS, or production rate limiting. Use HTTPS and deployment-managed secrets before exposing the service beyond local development.
