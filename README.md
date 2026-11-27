# Intelligent Waste Management and Smart Collection System

A centralized, beginner-friendly, full-stack web application built with **Python (Flask)**, **SQLite**, **Bootstrap 5**, and **Chart.js** to help citizens, municipal administrators, and waste collection workers coordinate waste pickups and monitor simulated smart dustbins.

> **Important Note:** This system implements a **deterministic, rule-based intelligent prioritization algorithm** using **simulated dustbin fill levels** updated manually by the administrator. It does not use trained AI/ML models or live physical IoT sensor hardware.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Problem Statement](#problem-statement)
- [Key Features](#key-features)
- [Technology Stack](#technology-stack)
- [Architecture Overview](#architecture-overview)
- [User Roles](#user-roles)
- [Project Folder Structure](#project-folder-structure)
- [Installation Instructions (Windows PowerShell)](#installation-instructions-windows-powershell)
- [Environment Configuration](#environment-configuration)
- [Database Initialization & Demo Data](#database-initialization--demo-data)
- [Demo Login Credentials (Local Testing Only)](#demo-login-credentials-local-testing-only)
- [Running the Application](#running-the-application)
- [Testing Instructions](#testing-instructions)
- [Screenshots](#screenshots)
- [Limitations](#limitations)
- [Future Scope](#future-scope)
- [License](#license)

---

## Project Overview

Urban waste collection often suffers from delayed pickups, overflowing public bins, lack of visibility for citizens, and unprioritized manual scheduling. The **Intelligent Waste Management and Smart Collection System** addresses these issues through role-based dashboards, an end-to-end collection lifecycle (`Pending -> Assigned -> In Progress -> Completed`), rule-based dustbin prioritization (`Normal`, `Medium`, `High`, `Critical`), and real-time analytics powered by SQLite and Chart.js.

## Problem Statement

Traditional municipal waste collection follows static routes regardless of actual bin fill levels or citizen demand. Consequently, high-traffic dustbins overflow before scheduled pickups while workers spend time visiting half-empty bins. This project provides a lightweight, transparent, rule-based scheduling platform where urgent bins and older pending requests are automatically surfaced at the top of collection queues.

## Key Features

- **Role-Based Authentication & Authorization:** Separate dashboards and access guards for Citizens, Administrators, and Waste Collection Workers using `Flask-Login` and `Werkzeug` password hashing.
- **Citizen Portal:** Submit categorized pickup requests (`Organic`, `Plastic`, `Paper`, `Electronic`, `General`), report overflowing public dustbins, track live statuses, cancel pending requests, and update personal profiles.
- **Administrator Portal:** Monitor KPI cards, receive critical dustbin alerts (`>= 95%`), manage workers and dustbins, update simulated fill levels, assign requests to active workers, filter queues, view 4 dynamic Chart.js analytics charts, and export CSV reports.
- **Worker Portal:** View assigned tasks automatically sorted by priority (`Critical -> High -> Medium -> Normal`) and age, transition tasks (`Assigned -> In Progress -> Completed`), add remarks, and automatically reset collected dustbin fill levels to `0%`.
- **Rule-Based Intelligent Prioritization:**
  - `0–49%` → **Normal**
  - `50–79%` → **Medium**
  - `80–94%` → **High**
  - `95–100%` → **Critical**
- **Data Integrity & Security:** CSRF protection on all state-changing forms (`Flask-WTF`), SQLAlchemy ORM parameterized queries, backend status transition validation, and duplicate active dustbin task prevention.

## Technology Stack

- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5, Bootstrap Icons, Chart.js, Jinja2
- **Backend:** Python 3, Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF, WTForms, Werkzeug
- **Database:** SQLite (`instance/waste_management.db`)
- **Testing:** `pytest` / `unittest` with isolated temporary SQLite databases

## Architecture Overview

The application follows a modular **Model-View-Template (MVT)** Flask architecture using the Application Factory pattern (`create_app` in `app.py`):

- **Presentation Layer (`templates/`, `static/`):** Responsive Bootstrap 5 UI with eco-themed styling (`#166534` Forest Green, `#16A34A` Emerald Green) and Chart.js visualizations.
- **Routing / Controller Layer (`routes/`):** Blueprints for `auth`, `citizen`, `admin`, and `worker` with `@role_required` decorators.
- **Business Logic Layer (`utils/priority.py`):** Fill-level validation, priority calculation, queue sorting, and valid state-transition rules.
- **Data Access Layer (`models.py`, `extensions.py`):** Normalized SQLAlchemy models (`User`, `Dustbin`, `CollectionRequest`, `CollectionTask`).

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed Mermaid diagrams.

## User Roles

1. **Citizen:** Registers publicly, submits waste pickup requests, reports overflowing public dustbins, tracks statuses, and cancels pending requests.
2. **Administrator:** Created via seed script; manages users, workers, dustbins, simulated fill levels, task assignments, reports, and CSV exports.
3. **Waste Collection Worker:** Created via seed script or administrator; executes assigned tasks, records remarks, and updates task completion.

## Project Folder Structure

```text
Intelligent-Waste-Management/
├── app.py
├── config.py
├── extensions.py
├── models.py
├── pytest.ini
├── requirements.txt
├── seed.py
├── .env.example
├── .gitignore
├── README.md
├── routes/
│   ├── __init__.py
│   ├── admin.py
│   ├── auth.py
│   ├── citizen.py
│   └── worker.py
├── utils/
│   ├── __init__.py
│   ├── decorators.py
│   └── priority.py
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── about.html
│   ├── auth/
│   ├── admin/
│   ├── citizen/
│   ├── worker/
│   └── errors/
├── static/
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   └── main.js
│   └── images/
│       └── eco-logo.svg
├── instance/
├── tests/
│   ├── __init__.py
│   ├── test_auth.py
│   ├── test_collection.py
│   └── test_priority.py
└── docs/
    ├── API_DOCUMENTATION.md
    ├── ARCHITECTURE.md
    ├── DATABASE_DESIGN.md
    ├── PROJECT_REPORT.md
    ├── SRS.md
    ├── TEST_CASES.md
    ├── USER_MANUAL.md
    └── VIVA_QUESTIONS.md
```

## Installation Instructions (Windows PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python seed.py
python app.py
```

> **Windows PowerShell Execution Policy Note:** If `.\venv\Scripts\Activate.ps1` is blocked because running scripts is disabled on your system, either allow it for the current terminal session only:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
> .\venv\Scripts\Activate.ps1
> ```
> or invoke the virtual environment's Python directly without activating:
> ```powershell
> .\venv\Scripts\python.exe seed.py
> .\venv\Scripts\python.exe app.py
>
> 
> .\venv\Scripts\python.exe seed.py
>  .\venv\Scripts\python.exe app.py
> ```

Once running, open your browser and navigate to:

[http://127.0.0.1:5000](http://127.0.0.1:5000)

## Environment Configuration

Copy `.env.example` to `.env` and set your own secret key before running:

```powershell
Copy-Item .env.example .env
```

Variables in `.env`:

- `FLASK_APP=app.py`
- `FLASK_ENV=development`
- `SECRET_KEY=<your-random-secret-key>`
- `DATABASE_URL=sqlite:///waste_management.db`

## Database Initialization & Demo Data

Running `python seed.py` initializes the SQLite database tables and populates sample data idempotently:

- **1** Administrator
- **5** Citizens
- **3** Waste Collection Workers
- **10** Smart Dustbins across multiple fill levels (`15%` to `98%`)
- **15** Sample Collection Requests across `Pending`, `Assigned`, `In Progress`, `Completed`, and `Cancelled`
- Associated Collection Tasks

## Demo Login Credentials (Local Testing Only)

> **Security Warning:** These credentials are strictly for local development and academic demonstration. Never use them in a production deployment.

| Role | Email | Password |
| :--- | :--- | :--- |
| **Administrator** | `admin@smartwaste.local` | `Admin@123` |
| **Citizen** | `citizen1@smartwaste.local` | `Citizen@123` |
| **Worker** | `worker1@smartwaste.local` | `Worker@123` |

## Running the Application

```powershell
.\venv\Scripts\Activate.ps1
python app.py
```

Visit [http://127.0.0.1:5000](http://127.0.0.1:5000).

## Testing Instructions

Tests use separate temporary SQLite databases so your local `instance/waste_management.db` is never modified:

```powershell
.\venv\Scripts\Activate.ps1
pytest -v
```

Or using Python's built-in `unittest` runner:

```powershell
python -m unittest discover -s tests -v
```

## Screenshots

*Note: Capture live screenshots after running `python app.py` and place them in `static/images/` or a `screenshots/` folder.*

- `[Placeholder: Home Page]`
- `[Placeholder: Citizen Dashboard & Request Form]`
- `[Placeholder: Admin Dashboard, Critical Alerts & Chart.js Analytics]`
- `[Placeholder: Manage Dustbins with Fill-Level Progress Bars]`
- `[Placeholder: Worker Priority Task Queue]`

## Limitations

- Uses simulated dustbin fill levels updated manually by the administrator rather than live physical ultrasonic/IoT sensors.
- Uses deterministic threshold rules instead of machine learning route optimization or predictive fill forecasting.
- Designed for single-municipality local SQLite deployment without email/SMS notification gateways.

## Future Scope

- Integration with MQTT/HTTP IoT ultrasonic bin sensors for automated fill-level updates.
- Interactive GIS/Leaflet map view with route optimization for collection trucks.
- Automated SMS/Email notifications when requests are assigned or completed.
- Multi-zone municipal partitioning and shift scheduling.

## License

This project is developed as a B.Tech Computer Science final-year academic project and is intended for educational and demonstration purposes.
