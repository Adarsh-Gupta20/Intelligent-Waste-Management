# Test Cases & Execution Report

## Test Environment

- **Test Runner:** `pytest 8.3.4` (`.\venv\Scripts\pytest.exe -v`)
- **Database:** Separate temporary SQLite test databases per test case (`tempfile.mkstemp(suffix=".db")`) via `TestConfig`
- **Test Suites:** `tests/test_auth.py`, `tests/test_priority.py`, `tests/test_collection.py`
- **Observed Result:** **11 passed in 14.08s** (0 failures, 0 skipped)

---

## Executed Test Cases

| Test Case ID | Description | Input / Action | Expected Result | Actual Result | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-01** | Successful citizen registration | `POST /register` with valid name, unique email `alice@test.local`, phone, address, matching passwords | Redirects to login with `"Registration successful"`, user saved with `role='citizen'` | HTTP 200 after redirect, user persisted in SQLite with `role='citizen'` | **Passed** |
| **TC-02** | Duplicate email registration blocked | `POST /register` twice using `dup@test.local` and `DUP@test.local` | Second registration rejected with `"already exists"` message | HTTP 200 with `"already exists"` flash message; no duplicate row created | **Passed** |
| **TC-03** | Valid and invalid login | `POST /login` with wrong password, then valid `admin@test.local` credentials | Invalid login shows error flash; valid login redirects to Admin Dashboard | Wrong password showed `"Invalid email address or password"`; valid login opened `"Administrator Dashboard"` | **Passed** |
| **TC-04** | Role-based access control | Unauthenticated `GET /admin/dashboard`; Citizen accessing `/admin/dashboard` & `/worker/dashboard`; Worker accessing `/admin/dashboard` & `/citizen/dashboard` | Unauthenticated redirected to `/login` (`302`); unauthorized roles receive `403` | Redirect `302` to `/login` when anonymous; HTTP `403` on all unauthorized role routes; HTTP `200` on authorized dashboards | **Passed** |
| **TC-05** | Dustbin priority calculation thresholds | `calculate_priority()` called with `0, 49, 50, 79, 80, 94, 95, 100` | `Normal` (0–49), `Medium` (50–79), `High` (80–94), `Critical` (95–100) | All boundary inputs returned exact expected priority labels | **Passed** |
| **TC-06** | Invalid fill levels rejected | `validate_fill_level()`, `calculate_priority()`, and `Dustbin(fill_level=150)` with `-1, 101, None, "abc", True, 55.5` | Raises `ValueError` for all invalid values | `ValueError` raised across all invalid inputs and ORM validation | **Passed** |
| **TC-07** | Priority queue ordering | Sort `Normal (older)`, `High (newer)`, `High (older)`, `Critical (newest)` using `priority_sort_key` | Order: `Critical` -> `High (older)` -> `High (newer)` -> `Normal` | Returned exact order `['D', 'C', 'B', 'A']` | **Passed** |
| **TC-08** | Waste collection request creation & unauthorized access | Citizen A creates pickup request; Citizen B attempts `POST /citizen/requests/<id>/cancel` | Request created as `Pending`; Citizen B receives HTTP `403` | Request persisted as `Pending`; Citizen B received HTTP `403` | **Passed** |
| **TC-09** | Duplicate dustbin collection task prevention | Admin creates task for `BIN-900` twice via `POST /admin/dustbins/<id>/create-task` | First succeeds (`Pending`, `Critical`); second blocked with `"Duplicate prevented"` | First created 1 request; second flashed `"Duplicate prevented"`, count remained 1 | **Passed** |
| **TC-10** | Status transition validation, assignment, and fill-level reset | Test invalid `Pending->Completed`, `Assigned->Cancelled`, `Assigned->Completed`; execute `Pending->Assigned->In Progress->Completed`; unauthorized Worker B `start` | Invalid transitions raise `ValueError` / flash error; Worker B gets `403`; valid completion resets `BIN-900` `fill_level` to `0` (`Normal`) | All invalid transitions rejected; Worker B got `403`; completion set `status='Completed'`, `fill_level=0`, `priority='Normal'`, and `last_collected_at` | **Passed** |
| **TC-11** | Pending cancellation, overflow report duplicate check, dustbin delete guard, CSV export, and real DB analytics | Citizen cancels `Pending` request, reports `BIN-900` twice; Admin attempts delete on referenced bin, downloads `/admin/reports/export`, views `/admin/dashboard` | Cancel succeeds; 2nd overflow report blocked; referenced bin delete blocked; CSV `text/csv` returned; analytics match DB records | All assertions passed (`Pending`->`Cancelled`, duplicate report blocked, bin delete blocked, `text/csv` contained `BIN-900`, dashboard showed `"Critical Dustbin Alert"`) | **Passed** |
