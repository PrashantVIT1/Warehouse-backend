# Warehouse Management System — Backend

Django REST Framework API for the Warehouse Management System: JWT authentication, role-based access control (RBAC), warehouse location/pallet management, shuttle status, and occupancy analytics.

**Frontend:** [Warehouse-frontend](https://github.com/PrashantVIT1/Warehouse-frontend)
**Design doc:** [DESIGN.md](https://github.com/PrashantVIT1/Warehouse-frontend/blob/master/DESIGN.md) · **AI usage:** [AI_USAGE.md](https://github.com/PrashantVIT1/Warehouse-frontend/blob/master/AI_USAGE.md)

## Stack

- Python 3.12+, Django 5.2, Django REST Framework, SimpleJWT (rotating refresh tokens)
- SQLite by default (dev/evaluation); PostgreSQL via `DATABASE_URL` (`dj-database-url`, Neon-compatible, SSL)
- WhiteNoise for static files; Gunicorn as production server

## Project layout

```
├── backend/        # Django project: settings.py, urls.py, wsgi.py
├── users/          # Auth: JWT login, settings, admin user management
├── rbac/           # Roles, permissions, HasRBACPermission enforcement
├── warehouse/      # Locations, pallets, load/unload, shuttle, dashboard stats
├── api/            # Health check endpoint
├── evaluation.json # Evaluator contract (env, setup_commands, ready_path)
└── render.yaml     # Render deployment blueprint
```

## Local setup

```bash
cd Warehouse-backend
python -m venv venv && venv\Scripts\activate   # or: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env                          # fill in values
python manage.py migrate
python manage.py seed_demo                      # requires EVAL_*_PASSWORD env vars
python manage.py runserver                      # http://localhost:8000
```

Health check: `GET http://localhost:8000/api/health/` → `{"status":"ok"}`

### Demo accounts

`python manage.py seed_demo` creates three accounts (passwords come from env vars, never committed):

| Username | Role |
|---|---|
| `demo_admin` | Admin (full access + user management) |
| `demo_auditor` | Auditor (read-only + dashboard) |
| `demo_technician` | Technician (load/unload pallets) |

Required env vars for seeding: `EVAL_ADMIN_PASSWORD`, `EVAL_AUDITOR_PASSWORD`, `EVAL_TECHNICIAN_PASSWORD` (12–128 chars, no whitespace, distinct).

## Environment variables

See `.env.example`. Key variables:

| Variable | Purpose |
|---|---|
| `ENVIRONMENT` | `development` (default) or `production` |
| `SECRET_KEY` | Django secret key — **required** when `ENVIRONMENT=production` |
| `DATABASE_URL` | Postgres URL (e.g. Neon). Unset → SQLite (`SQLITE_PATH` overrides path) |
| `DJANGO_ALLOWED_HOSTS` / `ALLOWED_HOST` | Comma-separated allowed hosts |
| `CORS_ALLOWED_ORIGINS` | Allowed frontend origins |
| `FRONTEND_URL` | Frontend origin (auto-added to CORS in production) |
| `EVAL_*_PASSWORD` | Demo account passwords for `seed_demo` |

## API overview

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/auth/token/` | — | Login → JWT pair (includes user roles) |
| POST | `/auth/token/refresh/` | — | Rotate refresh token |
| GET | `/auth/admin/users/` | Admin | List users |
| POST | `/auth/admin/create-user/` | Admin | Create user |
| POST | `/auth/admin/reset-password/` | Admin | Reset user password |
| POST | `/auth/admin/assign-role/` | Admin | Assign role |
| POST | `/auth/admin/remove-access/` | Admin | Deactivate user |
| GET | `/auth/user/settings/` | ✓ | User preferences |
| GET | `/api/health/` | — | Health check |
| GET | `/api/warehouse/map/` | ✓ | 5×5 location grid with pallet state |
| GET | `/api/warehouse/pallets/<id>/` | ✓ | Pallet details |
| POST | `/api/warehouse/pallets/load/` | Admin/Technician | Load pallet into location |
| POST | `/api/warehouse/pallets/unload/` | Admin/Technician | Unload pallet from location |
| GET | `/api/warehouse/shuttle-status/` | ✓ | Shuttle status |
| GET | `/api/warehouse/dashboard-stats/` | Admin/Auditor | Occupancy KPIs |
| GET | `/api/warehouse/occupancy-history/` | Admin/Auditor | 7-day occupied/free history |

All warehouse endpoints enforce RBAC server-side via `HasRBACPermission` — the frontend's role guards are cosmetic only.

## Tests

```bash
python manage.py test          # 28 tests (users + warehouse + RBAC)
pytest                         # alternative runner
```

## Deployment

Deployed on **Render** (see `render.yaml` blueprint): build runs `collectstatic` + `migrate`, start is `gunicorn backend.wsgi:application`, health check `/api/health/`. Database: **Neon PostgreSQL** via `DATABASE_URL`. Set `ENVIRONMENT=production`, `SECRET_KEY`, `DATABASE_URL`, `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `FRONTEND_URL`, and `EVAL_*_PASSWORD` in the Render dashboard.

SQLite remains the default when `DATABASE_URL` is unset, so local development and evaluation are unaffected.
