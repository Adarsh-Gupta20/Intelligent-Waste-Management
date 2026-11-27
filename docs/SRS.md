# Software Requirements Specification (SRS)
## Intelligent Waste Management and Smart Collection System

---

## 1. Introduction

This Software Requirements Specification (SRS) defines the functional, non-functional, architectural, database, and security requirements for the **Intelligent Waste Management and Smart Collection System**, a web-based civic waste collection management application developed as a B.Tech Computer Science final-year academic project.

## 2. Purpose

The purpose of this document is to provide a clear, complete, and verifiable specification of system behavior for developers, evaluators, and end users (Citizens, Administrators, and Waste Collection Workers).

## 3. Project Scope

The system provides a centralized Flask web application backed by SQLite that enables:
- Citizens to submit categorized waste pickup requests, report overflowing public dustbins, track progress, and cancel pending requests.
- Administrators to monitor simulated smart dustbin fill levels, receive critical alerts, manage workers and dustbins, assign collection tasks, view real-time analytics charts, and export CSV reports.
- Collection workers to view priority-ordered tasks, update collection lifecycle statuses, record completion remarks, and automatically reset emptied dustbins.

Out of scope: physical IoT hardware integration, trained AI/ML models, paid third-party map/SMS APIs, and multi-tenant cloud microservices.

## 4. Problem Statement

Municipal waste collection processes often rely on fixed schedules and manual phone or paper-based complaint tracking. This leads to overflowing public dustbins in high-density areas, delayed citizen pickups, lack of transparency in request resolution, and inefficient allocation of collection workers.

## 5. Project Objectives

1. Digitize citizen waste pickup requests and public dustbin overflow reporting.
2. Provide role-based dashboards tailored to Citizens, Administrators, and Collection Workers.
3. Implement a deterministic, rule-based intelligent prioritization algorithm based on simulated dustbin fill levels (`0–100%`).
4. Enforce a validated collection workflow (`Pending -> Assigned -> In Progress -> Completed`) with cancellation support for pending requests.
5. Present real-time database-backed operational analytics using Chart.js and downloadable CSV reports.

## 6. Existing System

In conventional municipal waste systems:
- Collection vehicles follow static daily routes regardless of actual dustbin fill levels.
- Citizens submit complaints via phone calls or physical registers without real-time status tracking.
- Supervisors maintain manual spreadsheets for worker task assignment and reporting.

## 7. Limitations of the Existing System

- No automated priority ordering for overflowing bins.
- High risk of duplicate complaint entries for the same public bin.
- Zero visibility for citizens after submitting a pickup request.
- Difficult and error-prone monthly reporting and audit trails.

## 8. Proposed System

The proposed web application centralizes all collection workflows in a single responsive portal. Simulated dustbin fill levels automatically drive priority classifications (`Normal`, `Medium`, `High`, `Critical`), surface critical alerts on the Admin Dashboard, order task queues so high-priority and older pending items appear first, and automatically reset dustbin fill levels to `0%` upon task completion.

## 9. Advantages of the Proposed System

- Simple, maintainable monolithic Flask architecture easy to demonstrate and explain.
- Transparent, deterministic prioritization rules requiring no external AI infrastructure.
- Prevents duplicate active collection tasks on the same dustbin.
- Real-time Chart.js metrics derived directly from SQLite records.
- Clean role separation and CSRF-protected forms.

## 10. Functional Requirements

### Authentication & Profile Management
- **FR-01:** The system shall allow new citizens to register with full name, unique email, phone number, address, and password.
- **FR-02:** The system shall reject duplicate email registrations (case-insensitive) with an informative validation error.
- **FR-03:** The system shall authenticate users via email and password and redirect them to their role-specific dashboard (`citizen`, `admin`, or `worker`).
- **FR-04:** The system shall prevent deactivated accounts (`is_active = False`) from logging in.
- **FR-05:** Authenticated users shall be able to view and update their profile (`full_name`, `phone`, `address`) and optionally change their password.
- **FR-06:** Authenticated users shall be able to log out securely via POST with CSRF verification.

### Citizen Features
- **FR-07:** Citizens shall be able to submit waste collection requests specifying name, contact number, address, area, waste category (`Organic Waste`, `Plastic Waste`, `Paper Waste`, `Electronic Waste`, `General Waste`), preferred pickup date, and description.
- **FR-08:** Citizens shall be able to report overflowing public dustbins from the registered dustbin list.
- **FR-09:** Citizens shall be able to view their request history and filter requests by status.
- **FR-10:** Citizens shall be able to cancel only their own requests whose status is `Pending`.

### Administrator Features
- **FR-11:** Administrators shall view real-time dashboard statistics: total citizens, total workers, total dustbins, pending requests, assigned/in-progress requests, completed requests, and critical dustbins.
- **FR-12:** Administrators shall be able to view all users, filter by role, add new worker accounts, edit worker profiles, and activate/deactivate accounts (excluding self-deactivation).
- **FR-13:** Administrators shall be able to add, edit, and delete dustbins when no collection requests reference them.
- **FR-14:** Administrators shall be able to update simulated dustbin fill levels (`0–100`) and trigger automatic priority recalculation.
- **FR-15:** Administrators shall be able to create collection tasks for overflowing dustbins while preventing duplicate active tasks for the same dustbin.
- **FR-16:** Administrators shall be able to filter collection requests by status, area, date, and priority, and assign `Pending` requests to active workers.
- **FR-17:** Administrators shall be able to view four Chart.js visualizations and export filtered collection history as a CSV file.

### Worker Features
- **FR-18:** Workers shall view their assigned active tasks ordered by priority (`Critical > High > Medium > Normal`) and oldest creation timestamp first.
- **FR-19:** Workers shall be able to start an `Assigned` task (transitioning to `In Progress`) and complete an `In Progress` task (transitioning to `Completed`) with optional remarks.
- **FR-20:** Upon completing a dustbin-linked task, the system shall reset the dustbin `fill_level` to `0` and record `last_collected_at`.

### Intelligent Prioritization & Workflow
- **FR-21:** The system shall validate dustbin fill levels to remain integers between `0` and `100` inclusive.
- **FR-22:** The system shall calculate priority strictly using: `0–49 -> Normal`, `50–79 -> Medium`, `80–94 -> High`, `95–100 -> Critical`.
- **FR-23:** The system shall enforce valid status transitions (`Pending -> Assigned | Cancelled`, `Assigned -> In Progress`, `In Progress -> Completed`) on the backend.

## 11. Non-Functional Requirements

- **NFR-01 (Usability):** The UI shall be responsive across desktop and mobile viewports using Bootstrap 5 with clear empty states and confirmation dialogs.
- **NFR-02 (Security):** Passwords shall be hashed using Werkzeug (`scrypt`/`pbkdf2`); state-changing POST forms shall enforce Flask-WTF CSRF tokens.
- **NFR-03 (Authorization):** Unauthorized role access or cross-user record modification shall return HTTP `403 Forbidden`.
- **NFR-04 (Performance):** Local SQLite queries and page renders for typical municipal datasets shall respond in under 1 second on standard student hardware.
- **NFR-05 (Maintainability):** Code shall be modularized into `routes/`, `utils/`, `models.py`, and `templates/` with automated tests.
- **NFR-06 (Portability):** The application shall run locally on Windows, macOS, or Linux using Python 3 and a standard virtual environment without Docker or external servers.

## 12. Hardware Requirements

- **Processor:** Dual-core CPU (Intel i3 / AMD Ryzen 3 or equivalent) or higher
- **RAM:** Minimum 4 GB (8 GB recommended)
- **Storage:** Minimum 500 MB free disk space for Python virtual environment, SQLite DB, and documentation
- **Display:** 1280x720 or higher resolution

## 13. Software Requirements

- **Operating System:** Windows 10/11 (PowerShell), Linux, or macOS
- **Runtime:** Python 3.10+ (Verified on Python 3.14.6)
- **Libraries:** Flask 3.1.0, Flask-SQLAlchemy 3.1.1, Flask-Login 0.6.3, Flask-WTF 1.2.2, WTForms 3.2.1, Werkzeug 3.1.3, python-dotenv 1.0.1, pytest 8.3.4
- **Frontend CDNs:** Bootstrap 5.3, Bootstrap Icons 1.11, Chart.js 4.4
- **Browser:** Modern Chrome, Edge, or Firefox with JavaScript enabled

## 14. User Characteristics

- **Citizens:** General public users with basic web browser literacy; need clear forms and simple status badges.
- **Administrators:** Municipal staff familiar with operational dashboards, filtering tables, and CSV spreadsheets.
- **Collection Workers:** Field personnel using mobile or desktop browsers to check prioritized task lists and tap Start/Complete buttons.

## 15. System Constraints

- No physical IoT hardware or real-time telemetry streams; dustbin fill levels are simulated manually by admins.
- No external paid APIs, AI/ML model inference, or Docker containers.
- Single SQLite database file (`instance/waste_management.db`) designed for local demonstration and academic evaluation.

## 16. Assumptions and Dependencies

- Users have an internet connection when loading Bootstrap 5, Bootstrap Icons, and Chart.js from CDN (or local copies if adapted for offline use).
- Administrator and initial worker accounts are provisioned via `seed.py` prior to demonstration.
- Date/time comparisons use UTC timestamps on the server.

## 17. Feasibility Study

### Technical Feasibility
The project uses mature, lightweight open-source Python technologies (Flask, SQLAlchemy, SQLite) and standard web standards (HTML5, Bootstrap 5, Chart.js), making it completely feasible to build, run, and test on a standard laptop.

### Economic Feasibility
All frameworks, databases, and libraries used are free and open-source with zero licensing, cloud hosting, or external API costs.

### Operational Feasibility
Role-specific dashboards, intuitive navigation sidebars, color-coded badges, and automated queue ordering minimize training effort for citizens, administrators, and field workers.

## 18. System Architecture

The system employs a layered Flask MVT architecture with blueprints (`auth`, `citizen`, `admin`, `worker`), shared utilities (`utils/priority.py`, `utils/decorators.py`), SQLAlchemy ORM models (`models.py`), and Jinja2 templates (`templates/`). Detailed diagrams are provided in [ARCHITECTURE.md](ARCHITECTURE.md).

## 19. Database Requirements

Four normalized relational tables in SQLite: `users`, `dustbins`, `collection_requests`, and `collection_tasks`, linked via foreign keys with uniqueness and nullability constraints. Detailed schema definitions are provided in [DATABASE_DESIGN.md](DATABASE_DESIGN.md).

## 20. Security Requirements

- Werkzeug password hashing (`generate_password_hash` / `check_password_hash`).
- Flask-Login session cookies protected by `SECRET_KEY` loaded from environment variables.
- Role-based decorators (`@role_required`) and object-ownership verification (`citizen_id == current_user.id`, `worker_id == current_user.id`).
- Flask-WTF CSRF tokens on all POST forms.
- Parameterized SQLAlchemy ORM queries preventing SQL injection.

## 21. Acceptance Criteria

1. Citizens can register, log in, submit pickup requests, report overflowing dustbins, and cancel pending requests.
2. Admins can manage dustbins, update fill levels (`0–100`), observe automatic priority recalculation, prevent duplicate dustbin tasks, assign requests, view real DB Chart.js charts, and export CSVs.
3. Workers can view priority-ordered tasks, start and complete collections, and trigger automatic dustbin fill-level resets to `0%`.
4. All automated unit and integration tests pass against a temporary SQLite test database.

## 22. Future Scope

- Hardware IoT ultrasonic sensor integration via REST/MQTT endpoints.
- Map-based routing and geolocation clustering.
- Automated email/SMS alerts for critical dustbins and request updates.

## 23. Conclusion

This SRS establishes a complete, practical specification for an academic smart waste collection platform that balances clean software engineering practices with simplicity and clarity for evaluation.
