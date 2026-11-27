# Viva & Technical Interview Questions and Answers

## 1. Project Overview & Architecture

**Q1. What is the main objective of your project?**
**A:** To provide a centralized web platform connecting citizens, municipal administrators, and waste collection workers so citizen pickup requests and overflowing public dustbins are tracked, prioritized using deterministic rules, assigned to workers, and verified through completion.

**Q2. Why did you choose Flask instead of Django or Node.js?**
**A:** Flask is lightweight, explicit, and modular. Using Blueprints (`auth`, `citizen`, `admin`, `worker`) and the `create_app()` factory pattern keeps the codebase easy to read, test with temporary SQLite databases, and explain during code walkthroughs without boilerplate overhead.

**Q3. Does your project use AI/ML or real IoT sensors?**
**A:** No. As designed, it uses a **deterministic rule-based prioritization algorithm** operating on **simulated dustbin fill levels** (`0–100%`) entered manually by the administrator. It does not claim to run trained ML models or connect to physical hardware sensors.

---

## 2. Intelligent Prioritization & Workflow

**Q4. Explain your intelligent priority calculation algorithm.**
**A:** The `calculate_priority(fill_level)` function in `utils/priority.py` first validates that `fill_level` is an integer between `0` and `100` (`validate_fill_level`). It then maps:
- `0–49%` → `Normal`
- `50–79%` → `Medium`
- `80–94%` → `High`
- `95–100%` → `Critical`

**Q5. How do you break ties when two tasks have the same priority?**
**A:** `priority_sort_key` sorts by `(-PRIORITY_RANK[priority], created_at)`, placing higher-priority requests at the top and older requests first among equal priorities so no older task starves in the queue.

**Q6. How do you prevent duplicate collection tasks for the same dustbin?**
**A:** Before creating a dustbin task or citizen overflow report, `Dustbin.has_active_request()` checks whether any linked `CollectionRequest` currently has an active status (`Pending`, `Assigned`, or `In Progress`). If true, creation is blocked with a warning flash message.

**Q7. What happens when a worker completes a dustbin collection task?**
**A:** In `routes/worker.py`, `complete_task()` validates the transition `In Progress -> Completed`, records `completed_at` and optional `remarks`, and if `task.request.dustbin` is present, automatically resets `dustbin.fill_level = 0` and updates `dustbin.last_collected_at`.

---

## 3. Database & Security

**Q8. How does the database distinguish citizen requests from dustbin collection requests?**
**A:** `CollectionRequest` has nullable foreign keys `citizen_id` and `dustbin_id`. A household pickup has `citizen_id` set and `dustbin_id = None` (`Citizen Pickup`); an admin-triggered bin task has `citizen_id = None` and `dustbin_id` set (`Dustbin Task`); and a citizen overflow report has both set (`Overflow Report`).

**Q9. Why can't an administrator delete a dustbin that has historical requests?**
**A:** Because `CollectionRequest.dustbin_id` references `dustbins.id` for audit and analytics history. `Dustbin.can_delete()` checks `len(self.requests) == 0` and blocks deletion when historical or active requests exist.

**Q10. How did you implement security in this Flask application?**
**A:**
1. Passwords hashed with `werkzeug.security.generate_password_hash` (never stored in plain text).
2. Session authentication via `Flask-Login` with `SECRET_KEY` loaded from environment variables.
3. Role-based authorization via `@role_required(...)` returning `403` for unauthorized roles.
4. Object-level ownership checks so citizens can only cancel their own requests and workers can only update their own assigned tasks.
5. CSRF protection on all state-changing forms via `Flask-WTF` (`CSRFProtect`).
6. SQL injection prevention through parameterized SQLAlchemy ORM queries.

**Q11. How do you ensure tests don't corrupt your development database?**
**A:** Each test case in `tests/` creates a fresh temporary SQLite file via `tempfile.mkstemp(suffix=".db")` using `TestConfig`, initializes a clean schema, runs assertions, and deletes the temporary database in `tearDown()`.
