# System Architecture & Design Diagrams

This document contains Mermaid diagrams accurately reflecting the implemented **Intelligent Waste Management and Smart Collection System**.

---

## 1. System Architecture Diagram

```mermaid
flowchart TB
    subgraph Client["Presentation Layer (Browser)"]
        UI["HTML5 / CSS3 / Bootstrap 5 / Jinja2"]
        JS["JavaScript & Chart.js"]
    end

    subgraph App["Flask Application Layer (app.py)"]
        AuthBP["Auth Blueprint (routes/auth.py)"]
        CitizenBP["Citizen Blueprint (routes/citizen.py)"]
        AdminBP["Admin Blueprint (routes/admin.py)"]
        WorkerBP["Worker Blueprint (routes/worker.py)"]
        Guards["Role Decorators & CSRF (utils/decorators.py)"]
        Algo["Priority & Transition Rules (utils/priority.py)"]
    end

    subgraph Data["Data Access & Persistence Layer"]
        ORM["SQLAlchemy Models (models.py)"]
        DB[("SQLite Database\ninstance/waste_management.db")]
    end

    UI --> AuthBP
    UI --> CitizenBP
    UI --> AdminBP
    UI --> WorkerBP
    JS --> AdminBP
    JS --> CitizenBP

    AuthBP --> Guards
    CitizenBP --> Guards
    AdminBP --> Guards
    WorkerBP --> Guards

    CitizenBP --> Algo
    AdminBP --> Algo
    WorkerBP --> Algo

    AuthBP --> ORM
    CitizenBP --> ORM
    AdminBP --> ORM
    WorkerBP --> ORM
    ORM --> DB
```

---

## 2. Use Case Diagram

```mermaid
flowchart LR
    Citizen(["Citizen"])
    Admin(["Administrator"])
    Worker(["Collection Worker"])

    subgraph System["Intelligent Waste Management System"]
        UC1(["Register & Login"])
        UC2(["Update Profile"])
        UC3(["Submit Waste Pickup Request"])
        UC4(["Report Overflowing Dustbin"])
        UC5(["Track & Cancel Pending Request"])
        UC6(["Manage Dustbins & Fill Levels"])
        UC7(["Manage Users & Workers"])
        UC8(["Assign Requests & Dustbin Tasks"])
        UC9(["View Analytics & Export CSV"])
        UC10(["View Priority-Ordered Tasks"])
        UC11(["Start & Complete Collection Task"])
    end

    Citizen --> UC1
    Citizen --> UC2
    Citizen --> UC3
    Citizen --> UC4
    Citizen --> UC5

    Admin --> UC1
    Admin --> UC2
    Admin --> UC6
    Admin --> UC7
    Admin --> UC8
    Admin --> UC9

    Worker --> UC1
    Worker --> UC2
    Worker --> UC10
    Worker --> UC11
```

---

## 3. Data Flow Diagram — Level 0 (Context Diagram)

```mermaid
flowchart LR
    Citizen["Citizen"] -- "Registration, Pickup Request, Overflow Report" --> Core(("Intelligent Waste\nManagement System"))
    Core -- "Request Status & Dashboard" --> Citizen

    Admin["Administrator"] -- "Dustbin Data, Simulated Fill Levels, Worker Assignment" --> Core
    Core -- "Critical Alerts, Analytics Charts, CSV Reports" --> Admin

    Worker["Collection Worker"] -- "Start Task, Complete Task, Remarks" --> Core
    Core -- "Priority-Ordered Assigned Tasks" --> Worker
```

---

## 4. Data Flow Diagram — Level 1

```mermaid
flowchart TD
    C["Citizen"] -->|"1. Credentials / Request"| P1(("1.0 Authentication\n& Profile"))
    A["Administrator"] -->|"1. Credentials / Worker CRUD"| P1
    W["Worker"] -->|"1. Credentials"| P1
    P1 <--> D1[("D1: Users Table")]

    C -->|"2. Pickup / Overflow Request"| P2(("2.0 Request &\nDustbin Management"))
    A -->|"2. Bin Updates & Task Creation"| P2
    P2 <--> D2[("D2: Dustbins Table")]
    P2 <--> D3[("D3: Collection Requests Table")]

    P2 -->|"Fill Level"| P3(("3.0 Rule-Based\nPriority Engine"))
    P3 -->|"Normal / Medium / High / Critical"| D3

    A -->|"4. Assign Worker"| P4(("4.0 Task Assignment\n& Execution"))
    W -->|"4. Start / Complete + Remarks"| P4
    P4 <--> D3
    P4 <--> D4[("D4: Collection Tasks Table")]
    P4 -->|"Reset Fill Level to 0%"| D2

    D2 --> P5(("5.0 Analytics &\nCSV Reporting"))
    D3 --> P5
    D4 --> P5
    P5 -->|"Charts & CSV"| A
```

---

## 5. Activity Diagram

```mermaid
flowchart TD
    Start(["Start"]) --> Login["User Logs In"]
    Login --> RoleCheck{"Check User Role"}

    RoleCheck -- "Citizen" --> CitAct["Submit Request or Report Bin"]
    CitAct --> Pending(["Status: Pending"])

    RoleCheck -- "Admin" --> BinMon["Update Simulated Fill Level"]
    BinMon --> CalcPri["Calculate Priority (Normal/Medium/High/Critical)"]
    CalcPri --> CritCheck{"Critical >= 95%?"}
    CritCheck -- "Yes" --> Alert["Show Dashboard Alert & Create Task"]
    CritCheck -- "No" --> ReviewQ["Review Priority Queue"]
    Alert --> ReviewQ
    Pending --> ReviewQ
    ReviewQ --> Assign["Assign Active Worker"]
    Assign --> Assigned(["Status: Assigned"])

    RoleCheck -- "Worker" --> ViewTasks["View Priority-Ordered Tasks"]
    Assigned --> ViewTasks
    ViewTasks --> StartTask["Start Collection Task"]
    StartTask --> InProg(["Status: In Progress"])
    InProg --> Collect["Collect Waste & Enter Remarks"]
    Collect --> Complete["Mark Completed"]
    Complete --> BinCheck{"Linked Dustbin?"}
    BinCheck -- "Yes" --> ResetBin["Reset Fill Level to 0%"]
    BinCheck -- "No" --> EndNode(["End"])
    ResetBin --> EndNode
```

---

## 6. Sequence Diagram (End-to-End Collection Lifecycle)

```mermaid
sequenceDiagram
    actor Citizen
    actor Admin
    actor Worker
    participant App as Flask App & Priority Engine
    participant DB as SQLite Database

    Citizen->>App: POST /citizen/requests/new
    App->>DB: INSERT CollectionRequest (status='Pending')
    DB-->>App: Saved Request
    App-->>Citizen: Flash success & redirect

    Admin->>App: POST /admin/dustbins/<id>/fill (fill_level=96)
    App->>App: calculate_priority(96) -> 'Critical'
    App->>DB: UPDATE Dustbin & active request priority

    Admin->>App: POST /admin/requests/<id>/assign (worker_id)
    App->>App: transition_to('Assigned')
    App->>DB: UPDATE CollectionRequest + INSERT CollectionTask
    DB-->>App: Assigned

    Worker->>App: POST /worker/tasks/<id>/start
    App->>App: transition_to('In Progress')
    App->>DB: UPDATE status & started_at

    Worker->>App: POST /worker/tasks/<id>/complete (remarks)
    App->>App: transition_to('Completed')
    App->>DB: UPDATE status, completed_at & reset Dustbin fill_level=0
    DB-->>App: Updated
    App-->>Worker: Flash "Task marked as Completed!"
```

---

## 7. Class Diagram

```mermaid
classDiagram
    class User {
        +int id
        +str full_name
        +str email
        +str password_hash
        +str phone
        +str address
        +str role
        +bool is_active
        +datetime created_at
        +set_password(password)
        +check_password(password) bool
        +has_role(role_name) bool
    }

    class Dustbin {
        +int id
        +str bin_code
        +str location
        +str area
        +str waste_type
        +int fill_level
        +datetime last_collected_at
        +datetime updated_at
        +datetime created_at
        +priority() str
        +is_critical() bool
        +active_request() CollectionRequest
        +has_active_request() bool
        +can_delete() bool
    }

    class CollectionRequest {
        +int id
        +int citizen_id
        +int dustbin_id
        +str requester_name
        +str contact_number
        +str address
        +str area
        +str waste_type
        +str description
        +date preferred_date
        +str priority
        +str status
        +datetime created_at
        +datetime updated_at
        +request_type_label() str
        +can_cancel() bool
        +transition_to(new_status)
    }

    class CollectionTask {
        +int id
        +int request_id
        +int worker_id
        +datetime assigned_at
        +datetime started_at
        +datetime completed_at
        +str remarks
    }

    User "1" --> "0..*" CollectionRequest : submits
    Dustbin "1" --> "0..*" CollectionRequest : triggers
    CollectionRequest "1" --> "0..1" CollectionTask : assigned via
    User "1" --> "0..*" CollectionTask : executes
```

---

## 8. Waste Collection Workflow Diagram

```mermaid
stateDiagram-v2
    [*] --> Pending : Citizen Pickup / Overflow Report / Admin Dustbin Task
    Pending --> Assigned : Admin assigns active Worker
    Pending --> Cancelled : Citizen or Admin cancels
    Assigned --> InProgress : Assigned Worker starts task
    InProgress --> Completed : Assigned Worker completes task (resets linked bin to 0%)
    Completed --> [*]
    Cancelled --> [*]
```

---

## 9. Intelligent Priority Algorithm Flowchart

```mermaid
flowchart TD
    Input(["Input: fill_level"]) --> Valid{"Is integer and\n0 <= fill_level <= 100?"}
    Valid -- "No" --> Err(["Raise ValueError"])
    Valid -- "Yes" --> C1{"fill_level >= 95?"}
    C1 -- "Yes" --> Crit(["Return 'Critical' + Dashboard Alert"])
    C1 -- "No" --> C2{"fill_level >= 80?"}
    C2 -- "Yes" --> High(["Return 'High'"])
    C2 -- "No" --> C3{"fill_level >= 50?"}
    C3 -- "Yes" --> Med(["Return 'Medium'"])
    C3 -- "No" --> Norm(["Return 'Normal'"])
```
