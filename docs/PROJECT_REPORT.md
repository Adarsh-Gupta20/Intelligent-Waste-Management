# Project Report
## Intelligent Waste Management and Smart Collection System

---

## Title Page

- **Project Title:** Intelligent Waste Management and Smart Collection System
- **Degree:** Bachelor of Technology (B.Tech) in Computer Science and Engineering
- **Submitted By:** `[Student Name(s) / Roll Number(s) — To be filled by student]`
- **Guided By:** `[Faculty Guide Name & Designation — To be filled by student]`
- **Department / Institution:** `[Department & College Name — To be filled by student]`
- **Academic Year:** `[Academic Year — To be filled by student]`

---

## Abstract

Rapid urbanization has increased municipal solid waste generation, making static collection schedules inefficient and reactive. Overflowing public dustbins create sanitation hazards, while citizens lack transparent mechanisms to request pickups or track resolution. This project presents the **Intelligent Waste Management and Smart Collection System**, a lightweight full-stack web application built with Python (Flask), Flask-SQLAlchemy, Flask-Login, Flask-WTF, SQLite, Bootstrap 5, and Chart.js. The platform connects Citizens, Administrators, and Waste Collection Workers through role-based dashboards and enforces a validated four-stage collection lifecycle (`Pending -> Assigned -> In Progress -> Completed`). Instead of relying on expensive IoT sensor hardware or opaque machine learning models, the system implements a transparent, deterministic rule-based prioritization engine operating on simulated dustbin fill levels (`0–100%`) to classify urgency (`Normal`, `Medium`, `High`, `Critical`), generate critical overflow alerts, sort collection queues by priority and request age, prevent duplicate active dustbin tasks, and reset emptied dustbin fill levels to `0%` upon completion.

---

## Table of Contents

1. Introduction
2. Problem Statement
3. Objectives
4. Background and Literature Review
5. Existing and Proposed Systems
6. Requirement Analysis
7. Feasibility Study
8. System Design
9. Technology Stack
10. Database Design
11. Module Description
12. Intelligent Priority Algorithm
13. Implementation
14. Testing and Validation
15. Results and Discussion
16. Advantages
17. Limitations
18. Future Enhancements
19. Conclusion
20. References

---

## 1. Introduction

Effective solid waste management is essential for public health, environmental sustainability, and urban cleanliness. Many municipal bodies still coordinate pickups using fixed daily routes and manual registers. This project demonstrates how a clean, database-driven web platform can digitize citizen waste requests, simulate smart dustbin fill monitoring, prioritize high-risk bins using clear threshold rules, and provide actionable analytics to administrators.

## 2. Problem Statement

Conventional waste collection systems suffer from three major operational gaps: (a) lack of fill-level visibility causing public dustbins in busy areas to overflow before scheduled pickups, (b) absence of structured citizen request tracking and cancellation workflows, and (c) inability of supervisors to automatically prioritize urgent tasks over routine pickups or generate timely collection reports.

## 3. Objectives

- Build a role-based web application for Citizens, Administrators, and Waste Collection Workers.
- Allow citizens to submit categorized waste pickup requests, report overflowing public bins, track progress, and cancel pending requests.
- Implement a rule-based intelligent priority engine (`Normal`, `Medium`, `High`, `Critical`) based on simulated dustbin fill levels (`0–100%`).
- Enforce backend state-transition validation across `Pending -> Assigned -> In Progress -> Completed` (and `Cancelled` from `Pending`).
- Provide real-time SQLite-backed Chart.js analytics and CSV report exports.

## 4. Background and Literature Review

Modern smart city initiatives frequently combine sensor networks, cloud dashboards, and optimization models to improve municipal waste logistics. However, deploying physical ultrasonic sensors and machine learning pipelines incurs significant hardware, maintenance, and data-labeling costs unsuitable for small-scale or introductory municipal deployments. Therefore, academic and foundational civic prototypes often model bin telemetry through simulated fill-level inputs paired with deterministic rule-based threshold scheduling. This project adopts that practical paradigm so the core workflow, database integrity, prioritization logic, and analytics can be demonstrated reliably on standard local hardware without external dependencies.

*(Note: Specific academic journal citations should be added here by the student based on their university's bibliography format and reviewed literature.)*

## 5. Existing and Proposed Systems

### Existing System
- Fixed truck routes regardless of bin fullness.
- Manual complaint logs without unique tracking IDs or citizen status visibility.
- No automated duplicate detection or priority ordering.

### Proposed System
- Centralized Flask + SQLite web application accessible via browser.
- Automated priority classification from simulated fill levels (`0–100%`).
- Priority-sorted queues (`Critical -> High -> Medium -> Normal`, oldest first on ties).
- Automatic dustbin fill-level reset (`0%`) upon worker task completion.

## 6. Requirement Analysis

Detailed functional requirements (`FR-01` to `FR-23`) and non-functional requirements (`NFR-01` to `NFR-06`) are documented in [SRS.md](SRS.md). Core requirements span citizen registration and request management, administrator dustbin/user/task management, worker task execution, role-based access control, CSRF protection, and database-driven analytics.

## 7. Feasibility Study

- **Technical Feasibility:** Built entirely with Python 3, Flask, SQLite, Bootstrap 5, and Chart.js—standard technologies runnable on any student laptop.
- **Economic Feasibility:** Uses 100% open-source software with zero paid APIs, cloud fees, or hardware purchases.
- **Operational Feasibility:** Clean eco-themed UI, confirmation dialogs, color-coded badges, and intuitive sidebars ensure minimal learning curve for all three user roles.

## 8. System Design

The system uses a modular Flask Application Factory (`create_app()` in `app.py`) with four blueprints (`auth`, `citizen`, `admin`, `worker`), shared decorators (`utils/decorators.py`), and priority/transition logic (`utils/priority.py`). All architecture, use case, DFD (Level 0 & Level 1), activity, sequence, class, workflow, and algorithm flowchart diagrams are maintained in [ARCHITECTURE.md](ARCHITECTURE.md).

## 9. Technology Stack

- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5.3, Bootstrap Icons 1.11, Chart.js 4.4, Jinja2
- **Backend:** Python 3, Flask 3.1.0, Flask-SQLAlchemy 3.1.1, Flask-Login 0.6.3, Flask-WTF 1.2.2, WTForms 3.2.1, Werkzeug 3.1.3, python-dotenv 1.0.1
- **Database:** SQLite (`instance/waste_management.db`)
- **Testing:** `pytest` 8.3.4 / Python `unittest`

## 10. Database Design

The normalized relational schema consists of `users`, `dustbins`, `collection_requests`, and `collection_tasks`. Citizen requests, citizen overflow reports, and admin dustbin tasks are cleanly distinguished via nullable foreign keys `citizen_id` and `dustbin_id`. Complete table specifications and the Mermaid ERD are provided in [DATABASE_DESIGN.md](DATABASE_DESIGN.md).

## 11. Module Description

- **Authentication Module (`routes/auth.py`):** Citizen registration, normalized email login, active-account check, role-based redirect, secure POST logout, and profile/password updates.
- **Citizen Module (`routes/citizen.py`):** Personal dashboard, categorized waste pickup form, overflowing public dustbin reporting with duplicate guard, status-filtered history, and ownership-verified cancellation.
- **Administrator Module (`routes/admin.py`):** Dashboard KPIs, critical dustbin alert banner, dustbin CRUD & simulated fill-level updates, worker account management, multi-criteria request filtering, task assignment, Chart.js analytics, and CSV export.
- **Worker Module (`routes/worker.py`):** Priority-ordered task queue, `Assigned -> In Progress` start transition, `In Progress -> Completed` transition with optional remarks, and automatic dustbin fill-level reset to `0%`.
- **Priority & Security Utilities (`utils/`):** Deterministic fill-level validation, priority computation, queue sort key, valid state transition map, and `@role_required` access guard.

## 12. Intelligent Priority Algorithm

Implemented in `utils/priority.py`, the rule-based engine validates fill levels (`0 <= fill_level <= 100`, integer) and assigns priority as follows:
- `0–49%`: `Normal`
- `50–79%`: `Medium`
- `80–94%`: `High`
- `95–100%`: `Critical`

Active queues sort by `(-PRIORITY_RANK[priority], created_at)` so urgent tasks appear first and older tasks are never starved. When a linked dustbin task is completed, `fill_level` resets to `0` and `last_collected_at` is updated. This is explicitly a **rule-based intelligent system using simulated data**, not an AI/ML model or physical IoT integration.

## 13. Implementation

The project follows a structured modular layout (`app.py`, `config.py`, `extensions.py`, `models.py`, `seed.py`, `routes/`, `utils/`, `templates/`, `static/`, `tests/`, `docs/`). Security controls include Werkzeug password hashing, Flask-WTF CSRF protection on all state-changing forms, environment-configured `SECRET_KEY`, ORM parameterized queries, and custom `403`/`404` error pages.

## 14. Testing and Validation

Automated verification was performed using `pytest` with isolated temporary SQLite databases (`tests/test_auth.py`, `tests/test_priority.py`, `tests/test_collection.py`). All **11 test cases** passed (`11 passed in 14.08s`), covering registration, duplicate email rejection, login, role-based access (`403`/`302`), priority thresholds, invalid fill levels, priority sorting, request creation, duplicate dustbin task prevention, valid/invalid status transitions, unauthorized access blocks, dustbin fill-level reset, CSV export, and real database dashboard analytics. Full test records are documented in [TEST_CASES.md](TEST_CASES.md).

## 15. Results and Discussion

The idempotent `seed.py` script populates 1 admin, 5 citizens, 3 workers, 10 smart dustbins, and 15 sample collection requests across all statuses and waste categories. Live dashboard charts accurately reflect database records, critical dustbin alerts surface bins at `>= 95%` fill level, and completing a dustbin task resets its fill bar to `0%`.

*(Placeholder: Insert captured screenshots of Home, Citizen Dashboard, Admin Dashboard with Chart.js charts, Manage Dustbins, and Worker Tasks during final report binding.)*

## 16. Advantages

- Clean, readable, beginner-friendly Flask architecture.
- Transparent, deterministic prioritization without complex ML setup.
- Enforced workflow integrity and duplicate task prevention.
- Zero external paid APIs or hardware dependencies.

## 17. Limitations

- Dustbin fill levels are simulated manually by administrators rather than streamed from physical ultrasonic IoT sensors.
- No GPS/map-based shortest-path route optimization for collection vehicles.
- No live SMS or email notification dispatch.

## 18. Future Enhancements

- Connect ESP32/ultrasonic IoT sensors via authenticated HTTP/MQTT endpoints.
- Integrate Leaflet/OpenStreetMap visualizations for spatial bin monitoring and route planning.
- Add automated email/SMS alerts for critical overflows and pickup confirmations.

## 19. Conclusion

The **Intelligent Waste Management and Smart Collection System** successfully meets all academic and functional objectives by delivering a secure, responsive, well-tested, and easy-to-explain civic waste management web platform powered by rule-based prioritization and real-time analytics.

## 20. References

1. Flask Documentation — [https://flask.palletsprojects.com/](https://flask.palletsprojects.com/)
2. Flask-SQLAlchemy Documentation — [https://flask-sqlalchemy.palletsprojects.com/](https://flask-sqlalchemy.palletsprojects.com/)
3. Flask-Login Documentation — [https://flask-login.readthedocs.io/](https://flask-login.readthedocs.io/)
4. Flask-WTF Documentation — [https://flask-wtf.readthedocs.io/](https://flask-wtf.readthedocs.io/)
5. Bootstrap 5 Documentation — [https://getbootstrap.com/](https://getbootstrap.com/)
6. Chart.js Documentation — [https://www.chartjs.org/](https://www.chartjs.org/)
7. SQLite Documentation — [https://www.sqlite.org/docs.html](https://www.sqlite.org/docs.html)
