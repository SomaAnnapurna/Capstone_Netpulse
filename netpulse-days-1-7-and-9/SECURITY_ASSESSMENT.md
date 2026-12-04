# NetPulse Security Assessment

Scope: the existing Day 7 FastAPI + SQLAlchemy + SQLite service and React/Vite dashboard. Day 8 is a separate Django project and is out of scope.

| Area | Finding | Evidence and action |
| --- | --- | --- |
| Authentication | Confirmed issue before Day 9 | Device and analytics endpoints had no login requirement. Day 9 adds short-lived JWT bearer login and protects data routes. |
| Authorization | Confirmed issue before Day 9 | Device registration and status updates were public. Day 9 makes them admin-only; viewers retain read access. |
| Validation | Already protected in reviewed paths | Pydantic models validate device types, status, IPv4 addresses, field lengths, and pagination bounds. Review every new request field when adding routes. |
| SQL queries | Already protected in reviewed paths | SQLAlchemy expressions and bound parameters are used; no user-built SQL strings were found in reviewed repositories. |
| XSS | Already protected in reviewed paths | React renders API strings as text and does not use `dangerouslySetInnerHTML`. Keep this rule for future UI changes. |
| Error handling | Already protected in reviewed paths | Unexpected backend errors return a generic 500 body; expected domain errors have bounded messages. Auth errors use generic credentials messages. |
| Secrets | Requires local configuration | Day 7 had no signing secret. Day 9 reads `JWT_SECRET_KEY` from ignored `.env`; there is no hard-coded fallback. `.env.example` contains placeholders only. |
| Logging | Requires care | Structured logs mask common credential fields. Authentication does not log passwords, hashes, JWTs, or raw request bodies. The redaction processor is a flat-field backstop, not a recursive sanitizer. |
| CORS | Restricted by default, configured for the dashboard | The API permits only the local Vite origins `localhost:5173` and `127.0.0.1:5173`, plus the methods and headers used by the app. Revisit the allowlist when deployment origins change. |

The simulated device probe is a protected read-only check. Review of its route and service path found no network contact with a device, status update, or alert creation.

## Remaining deployment limits

The lab uses local HTTP and short-lived access tokens without refresh, revocation, MFA, password reset, HTTPS, or production rate limiting. Use HTTPS and deployment-managed secrets before exposing the service beyond local development. Demo credentials belong only in the ignored local `.env` file.
