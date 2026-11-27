# Database Design Document

## 1. Overview

The **Intelligent Waste Management and Smart Collection System** uses **SQLite** accessed through **Flask-SQLAlchemy**. The schema consists of four normalized relational tables (`users`, `dustbins`, `collection_requests`, and `collection_tasks`) designed to separate user accounts, public dustbin state, collection requests, and worker task execution.

---

## 2. Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    USERS {
        int id PK
        string full_name
        string email UK
        string password_hash
        string phone
        string address
        string role
        boolean is_active
        datetime created_at
    }

    DUSTBINS {
        int id PK
        string bin_code UK
        string location
        string area
        string waste_type
        int fill_level
        datetime last_collected_at
        datetime updated_at
        datetime created_at
    }

    COLLECTION_REQUESTS {
        int id PK
        int citizen_id FK "Nullable"
        int dustbin_id FK "Nullable"
        string requester_name
        string contact_number
        string address
        string area
        string waste_type
        text description
        date preferred_date
        string priority
        string status
        datetime created_at
        datetime updated_at
    }

    COLLECTION_TASKS {
        int id PK
        int request_id FK,UK
        int worker_id FK
        datetime assigned_at
        datetime started_at
        datetime completed_at
        text remarks
    }

    USERS ||--o{ COLLECTION_REQUESTS : "submits (citizen_id)"
    DUSTBINS ||--o{ COLLECTION_REQUESTS : "generates (dustbin_id)"
    COLLECTION_REQUESTS ||--o| COLLECTION_TASKS : "creates (request_id)"
    USERS ||--o{ COLLECTION_TASKS : "assigned_to (worker_id)"
```

---

## 3. Table Specifications

### 3.1 `users` Table

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Primary Key | Unique user identifier |
| `full_name` | String(120) | Not Null | Full name of user |
| `email` | String(150) | Unique, Not Null, Indexed | Login email (normalized lowercase) |
| `password_hash` | String(256) | Not Null | Werkzeug hashed password |
| `phone` | String(20) | Not Null, Default `""` | Contact phone number |
| `address` | String(255) | Not Null, Default `""` | Residential or depot address |
| `role` | String(20) | Not Null, Default `'citizen'` | `'citizen'`, `'admin'`, or `'worker'` |
| `is_active` | Boolean | Not Null, Default `True` | Controls login and task assignment eligibility |
| `created_at` | DateTime | Not Null | UTC creation timestamp |

### 3.2 `dustbins` Table

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Primary Key | Unique dustbin identifier |
| `bin_code` | String(30) | Unique, Not Null, Indexed | Unique code (e.g., `BIN-101`) |
| `location` | String(200) | Not Null | Street/landmark placement |
| `area` | String(100) | Not Null | Municipal zone or locality |
| `waste_type` | String(50) | Not Null | Designated waste category |
| `fill_level` | Integer | Not Null, Default `0` | Simulated percentage (`0–100`), validated in ORM |
| `last_collected_at` | DateTime | Nullable | Timestamp of most recent completed collection |
| `updated_at` | DateTime | Not Null | Last modification timestamp |
| `created_at` | DateTime | Not Null | Registration timestamp |

> **Computed Attribute:** `Dustbin.priority` is dynamically computed from `fill_level` via `calculate_priority(self.fill_level)` (`Normal`, `Medium`, `High`, `Critical`).

### 3.3 `collection_requests` Table

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Primary Key | Unique request identifier |
| `citizen_id` | Integer | Foreign Key (`users.id`), Nullable | Set for citizen pickup or citizen overflow report |
| `dustbin_id` | Integer | Foreign Key (`dustbins.id`), Nullable | Set for dustbin tasks and overflow reports |
| `requester_name` | String(120) | Nullable | Contact name entered on request form |
| `contact_number` | String(20) | Nullable | Contact phone entered on request form |
| `address` | String(255) | Not Null | Pickup address or dustbin location |
| `area` | String(100) | Not Null | Locality / area |
| `waste_type` | String(50) | Not Null | One of the 5 waste categories |
| `description` | Text | Not Null, Default `""` | Details or overflow notes |
| `preferred_date` | Date | Nullable | Requested collection date |
| `priority` | String(20) | Not Null, Default `'Normal'` | `'Normal'`, `'Medium'`, `'High'`, or `'Critical'` |
| `status` | String(20) | Not Null, Default `'Pending'` | `'Pending'`, `'Assigned'`, `'In Progress'`, `'Completed'`, `'Cancelled'` |
| `created_at` | DateTime | Not Null | Request creation timestamp |
| `updated_at` | DateTime | Not Null | Last status/priority update timestamp |

**Distinguishing Request Types (`request_type_label`):**
- `citizen_id != None` and `dustbin_id == None` → **Citizen Pickup**
- `citizen_id != None` and `dustbin_id != None` → **Overflow Report**
- `citizen_id == None` and `dustbin_id != None` → **Dustbin Task**

### 3.4 `collection_tasks` Table

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Primary Key | Unique task identifier |
| `request_id` | Integer | Foreign Key (`collection_requests.id`), Unique, Not Null | Enforces 1-to-1 assignment per request |
| `worker_id` | Integer | Foreign Key (`users.id`), Not Null | Assigned collection worker |
| `assigned_at` | DateTime | Not Null | Assignment timestamp |
| `started_at` | DateTime | Nullable | Timestamp when worker started task |
| `completed_at` | DateTime | Nullable | Timestamp when worker completed task |
| `remarks` | Text | Nullable | Optional field remarks from worker |

---

## 4. Integrity & Business Constraints

1. **Unique Task per Request:** `collection_tasks.request_id` has a `UNIQUE` constraint so a request cannot have conflicting parallel worker assignments.
2. **Duplicate Active Dustbin Task Prevention:** Application logic checks `dustbin.has_active_request()` (statuses `Pending`, `Assigned`, `In Progress`) before allowing a new request or overflow report for that `dustbin_id`.
3. **Referential Deletion Protection:** `Dustbin.can_delete()` blocks deletion of any dustbin referenced by historical `collection_requests`.
4. **Validated Fill Levels:** SQLAlchemy `@validates('fill_level')` guarantees `fill_level` is an integer between `0` and `100` inclusive.
