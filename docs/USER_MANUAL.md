# User Manual

## Intelligent Waste Management and Smart Collection System

---

## 1. Getting Started

1. Launch the server using `python app.py` and open [http://127.0.0.1:5000](http://127.0.0.1:5000).
2. Browse the **Home** and **About** pages to inspect live summary statistics and priority threshold rules.
3. Click **Register** to create a new Citizen account, or click **Login** to sign in with an existing or seeded demo account.

### Local Demo Accounts (Development Only)

| Role | Email | Password |
| :--- | :--- | :--- |
| **Administrator** | `admin@smartwaste.local` | `Admin@123` |
| **Citizen** | `citizen1@smartwaste.local` | `Citizen@123` |
| **Worker** | `worker1@smartwaste.local` | `Worker@123` |

---

## 2. Citizen Guide

1. **Dashboard (`/citizen/dashboard`):** View total, pending, active, and completed request counts, a Chart.js status breakdown, and public dustbin fill snapshots.
2. **Submit Pickup Request (`/citizen/requests/new`):**
   - Enter or confirm your name, contact number, pickup address, locality/area, waste category (`Organic`, `Plastic`, `Paper`, `Electronic`, `General`), preferred date, and notes.
   - Click **Submit Pickup Request**. Status starts as `Pending`.
3. **Report Overflowing Dustbin (`/citizen/report-dustbin`):**
   - Select the overflowing public dustbin from the dropdown and describe the issue.
   - If an active task already exists for that dustbin, the system notifies you and prevents duplicate submissions.
4. **Track & Cancel Requests (`/citizen/requests`):**
   - Filter requests by status.
   - Requests in `Pending` state display a **Cancel** button with a confirmation prompt. Once assigned to a worker, cancellation is disabled.
5. **Profile (`/profile`):** Update your name, phone number, address, or password.

---

## 3. Administrator Guide

1. **Admin Dashboard (`/admin/dashboard`):**
   - Review 7 operational KPI metrics, critical dustbin alerts (`>= 95%`), the top priority collection queue, and four live Chart.js charts.
2. **Manage Dustbins (`/admin/dustbins`):**
   - Register new dustbins with unique bin codes and simulated fill levels (`0–100%`).
   - Update any bin's simulated fill level directly in the table (`Update %`) to automatically recalculate its priority (`Normal`, `Medium`, `High`, `Critical`).
   - Click **Create Task** to place an overflowing bin into the collection queue (or assign a worker immediately).
   - Delete dustbins only when no collection requests reference them.
3. **Collection Requests (`/admin/requests`):**
   - Filter requests by status, priority, area, or date.
   - Select an active worker and click **Assign** on `Pending` requests (`Pending -> Assigned`).
4. **Manage Users (`/admin/users`):**
   - Filter accounts by role (`citizen`, `worker`, `admin`).
   - Add new worker accounts, edit worker details, or activate/deactivate accounts.
5. **Reports & CSV Export (`/admin/reports`):**
   - Filter historical records and click **Export Filtered CSV** to download `waste_collection_report.csv`.

---

## 4. Collection Worker Guide

1. **Worker Dashboard (`/worker/dashboard`) & Assigned Tasks (`/worker/tasks`):**
   - Active tasks appear sorted by priority (`Critical -> High -> Medium -> Normal`) and oldest date first.
2. **Start Collection:** Click **Start Task** / **Start Collection** on an `Assigned` task to change its status to `In Progress`.
3. **Complete Collection:** Enter optional collection remarks and click **Mark Completed** / **Complete**.
   - If the task is linked to a public dustbin, the system automatically resets that dustbin's fill level to `0%` and records the collection timestamp.
