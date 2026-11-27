# Route & Endpoint Documentation

All routes are served by Flask blueprints with session-based authentication (`Flask-Login`) and CSRF protection (`Flask-WTF`) on all state-changing `POST` endpoints.

---

## 1. Public & Error Routes (`app.py`)

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Public | Home page displaying live database summary counts and priority rules |
| `GET` | `/about` | Public | Project overview, rule-based algorithm explanation, and tech stack |
| `403` | Error Handler | Any | Renders `templates/errors/403.html` on forbidden access |
| `404` | Error Handler | Any | Renders `templates/errors/404.html` on missing routes/records |

---

## 2. Authentication & Profile Routes (`routes/auth.py`)

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET, POST` | `/register` | Public | Registers a new `citizen` account; rejects duplicate emails |
| `GET, POST` | `/login` | Public | Authenticates user, checks `is_active`, redirects to role dashboard |
| `POST` | `/logout` | `@login_required` | Securely clears session (CSRF protected) |
| `GET, POST` | `/profile` | `@login_required` | Updates `full_name`, `phone`, `address`, and optional password |

---

## 3. Citizen Routes (`routes/citizen.py`, `@role_required("citizen")`)

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/citizen/dashboard` | Citizen summary cards, Chart.js status chart, dustbin snapshot, recent requests |
| `GET, POST` | `/citizen/requests/new` | Submit a waste pickup request (`name`, `contact`, `address`, `area`, `waste_type`, `preferred_date`, `description`) |
| `GET, POST` | `/citizen/report-dustbin` | Report an overflowing public dustbin; blocks duplicate active requests for the same bin |
| `GET` | `/citizen/requests` | View citizen request history with optional `?status=` filter |
| `POST` | `/citizen/requests/<request_id>/cancel` | Cancels own `Pending` request; returns `403` if owned by another citizen |

---

## 4. Administrator Routes (`routes/admin.py`, `@role_required("admin")`)

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/admin/dashboard` | KPIs, critical dustbin alerts (`>=95%`), priority queue, and 4 Chart.js charts |
| `GET, POST` | `/admin/dustbins` | List registered dustbins (sorted highest fill first) and register new dustbins |
| `POST` | `/admin/dustbins/<dustbin_id>/edit` | Edit dustbin metadata and fill level; syncs active request priority |
| `POST` | `/admin/dustbins/<dustbin_id>/fill` | Update simulated fill level (`0–100`) and recalculate priority |
| `POST` | `/admin/dustbins/<dustbin_id>/delete` | Delete dustbin only if unreferenced by collection requests |
| `POST` | `/admin/dustbins/<dustbin_id>/create-task` | Create dustbin task (optional immediate worker assignment); prevents duplicates |
| `GET, POST` | `/admin/users` | View users (filterable by `?role=`) and add new collection workers |
| `POST` | `/admin/users/<user_id>/edit` | Edit worker profile (`full_name`, `phone`, `address`) |
| `POST` | `/admin/users/<user_id>/toggle-active` | Activate or deactivate user accounts (blocks self-deactivation) |
| `GET` | `/admin/requests` | View requests sorted by priority & age; filter by `status`, `area`, `date`, `priority` |
| `POST` | `/admin/requests/<request_id>/assign` | Assign `Pending` request to an active worker (`Pending -> Assigned`) |
| `POST` | `/admin/requests/<request_id>/cancel` | Cancel a `Pending` request (`Pending -> Cancelled`) |
| `GET` | `/admin/reports` | View collection history and 4 Chart.js analytics charts with filters |
| `GET` | `/admin/reports/export` | Download filtered collection report as `waste_collection_report.csv` (`text/csv`) |

---

## 5. Worker Routes (`routes/worker.py`, `@role_required("worker")`)

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/worker/dashboard` | Task counts, active tasks sorted by priority, and recently completed tasks |
| `GET` | `/worker/tasks` | Full list of active tasks (priority ordered) and completed history |
| `POST` | `/worker/tasks/<task_id>/start` | Start own `Assigned` task (`Assigned -> In Progress`); `403` for other workers |
| `POST` | `/worker/tasks/<task_id>/complete` | Complete own `In Progress` task with remarks; resets linked dustbin fill level to `0%` |
