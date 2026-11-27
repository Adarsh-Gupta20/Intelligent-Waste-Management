"""Idempotent database seed script for local development and demonstration.

Creates demo users (1 admin, 5 citizens, 3 workers), 10 smart dustbins with
varied simulated fill levels, 15 sample collection requests, and corresponding
collection tasks. Demo credentials are for local testing only.
"""

from datetime import date, datetime, timedelta, timezone

from app import create_app
from extensions import db
from models import CollectionRequest, CollectionTask, Dustbin, User


def _dt_days_ago(days: int, hour: int = 10) -> datetime:
    base = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=days)
    return base.replace(hour=hour, minute=0, second=0, microsecond=0)


def seed_database() -> None:
    app = create_app()
    with app.app_context():
        db.create_all()

        # 1. Users: 1 Admin, 5 Citizens, 3 Workers (Demo local-only credentials)
        users_spec = [
            {
                "full_name": "System Administrator",
                "email": "admin@smartwaste.local",
                "phone": "9800000001",
                "address": "Municipal Sanitation HQ, Civic Center",
                "role": "admin",
                "password": "Admin@123",
            },
            # 5 Citizens
            {
                "full_name": "Aarav Sharma",
                "email": "citizen1@smartwaste.local",
                "phone": "9811111101",
                "address": "12 Rose Avenue, Green Park",
                "role": "citizen",
                "password": "Citizen@123",
            },
            {
                "full_name": "Priya Nair",
                "email": "citizen2@smartwaste.local",
                "phone": "9811111102",
                "address": "45 Lake View Road, Sector 4",
                "role": "citizen",
                "password": "Citizen@123",
            },
            {
                "full_name": "Rohan Verma",
                "email": "citizen3@smartwaste.local",
                "phone": "9811111103",
                "address": "88 MG Road, Market Square",
                "role": "citizen",
                "password": "Citizen@123",
            },
            {
                "full_name": "Sneha Kulkarni",
                "email": "citizen4@smartwaste.local",
                "phone": "9811111104",
                "address": "19 Tech Enclave, Phase 2",
                "role": "citizen",
                "password": "Citizen@123",
            },
            {
                "full_name": "Vikram Patel",
                "email": "citizen5@smartwaste.local",
                "phone": "9811111105",
                "address": "7 Riverside Colony, North Zone",
                "role": "citizen",
                "password": "Citizen@123",
            },
            # 3 Workers
            {
                "full_name": "Rajesh Kumar",
                "email": "worker1@smartwaste.local",
                "phone": "9822222201",
                "address": "Depot A, Green Park",
                "role": "worker",
                "password": "Worker@123",
            },
            {
                "full_name": "Suresh Yadav",
                "email": "worker2@smartwaste.local",
                "phone": "9822222202",
                "address": "Depot B, Sector 4",
                "role": "worker",
                "password": "Worker@123",
            },
            {
                "full_name": "Meena Devi",
                "email": "worker3@smartwaste.local",
                "phone": "9822222203",
                "address": "Depot C, Market Square",
                "role": "worker",
                "password": "Worker@123",
            },
        ]

        user_map = {}
        for spec in users_spec:
            user = User.query.filter_by(email=spec["email"]).first()
            if user is None:
                user = User(
                    full_name=spec["full_name"],
                    email=spec["email"],
                    phone=spec["phone"],
                    address=spec["address"],
                    role=spec["role"],
                    is_active=True,
                )
                user.set_password(spec["password"])
                db.session.add(user)
                db.session.flush()
            user_map[spec["email"]] = user

        # 2. 10 Smart Dustbins with varied simulated fill levels
        dustbins_spec = [
            ("BIN-101", "Main Gate Park", "Green Park", "Organic Waste", 98, _dt_days_ago(5)),
            ("BIN-102", "Central Bus Stand", "Market Square", "Plastic Waste", 96, _dt_days_ago(4)),
            ("BIN-103", "Sector 4 Shopping Plaza", "Sector 4", "General Waste", 88, _dt_days_ago(3)),
            ("BIN-104", "IT Park Block B", "Phase 2", "Electronic Waste", 84, _dt_days_ago(7)),
            ("BIN-105", "University Library Lawn", "Green Park", "Paper Waste", 72, _dt_days_ago(2)),
            ("BIN-106", "Riverside Walk South", "North Zone", "Plastic Waste", 65, _dt_days_ago(6)),
            ("BIN-107", "Community Health Center", "Sector 4", "General Waste", 54, _dt_days_ago(4)),
            ("BIN-108", "City Railway Approach", "Market Square", "Organic Waste", 42, _dt_days_ago(2)),
            ("BIN-109", "Phase 2 Metro Exit", "Phase 2", "Paper Waste", 25, _dt_days_ago(1)),
            ("BIN-110", "Botanical Garden East", "North Zone", "Organic Waste", 15, _dt_days_ago(1)),
        ]

        bin_map = {}
        for code, loc, area, wtype, level, collected_at in dustbins_spec:
            dustbin = Dustbin.query.filter_by(bin_code=code).first()
            if dustbin is None:
                dustbin = Dustbin(
                    bin_code=code,
                    location=loc,
                    area=area,
                    waste_type=wtype,
                    fill_level=level,
                    last_collected_at=collected_at,
                )
                db.session.add(dustbin)
                db.session.flush()
            bin_map[code] = dustbin

        # 3. 15 Sample Collection Requests & Tasks (only seed if table is empty)
        if CollectionRequest.query.count() == 0:
            c1 = user_map["citizen1@smartwaste.local"]
            c2 = user_map["citizen2@smartwaste.local"]
            c3 = user_map["citizen3@smartwaste.local"]
            c4 = user_map["citizen4@smartwaste.local"]
            c5 = user_map["citizen5@smartwaste.local"]

            w1 = user_map["worker1@smartwaste.local"]
            w2 = user_map["worker2@smartwaste.local"]
            w3 = user_map["worker3@smartwaste.local"]

            today = date.today()

            requests_spec = [
                # 1-4: Pending requests (Citizen & Dustbin)
                {
                    "citizen": None,
                    "dustbin": bin_map["BIN-101"],
                    "address": bin_map["BIN-101"].location,
                    "area": bin_map["BIN-101"].area,
                    "waste_type": bin_map["BIN-101"].waste_type,
                    "description": "Critical dustbin fill alert at Main Gate Park.",
                    "preferred_date": today,
                    "priority": "Critical",
                    "status": "Pending",
                    "created_at": _dt_days_ago(1, 8),
                    "worker": None,
                },
                {
                    "citizen": c3,
                    "dustbin": bin_map["BIN-103"],
                    "address": bin_map["BIN-103"].location,
                    "area": bin_map["BIN-103"].area,
                    "waste_type": bin_map["BIN-103"].waste_type,
                    "description": "Citizen reported overflowing bin near Sector 4 plaza.",
                    "preferred_date": today,
                    "priority": "High",
                    "status": "Pending",
                    "created_at": _dt_days_ago(1, 9),
                    "worker": None,
                },
                {
                    "citizen": c1,
                    "dustbin": None,
                    "address": c1.address,
                    "area": "Green Park",
                    "waste_type": "Organic Waste",
                    "description": "Weekly garden trimmings and kitchen compost bags.",
                    "preferred_date": today + timedelta(days=1),
                    "priority": "Normal",
                    "status": "Pending",
                    "created_at": _dt_days_ago(0, 9),
                    "worker": None,
                },
                {
                    "citizen": c4,
                    "dustbin": None,
                    "address": c4.address,
                    "area": "Phase 2",
                    "waste_type": "Electronic Waste",
                    "description": "Old keyboard, monitor cables, and damaged router.",
                    "preferred_date": today + timedelta(days=2),
                    "priority": "Normal",
                    "status": "Pending",
                    "created_at": _dt_days_ago(0, 11),
                    "worker": None,
                },
                # 5-7: Assigned requests
                {
                    "citizen": None,
                    "dustbin": bin_map["BIN-102"],
                    "address": bin_map["BIN-102"].location,
                    "area": bin_map["BIN-102"].area,
                    "waste_type": bin_map["BIN-102"].waste_type,
                    "description": "Critical plastic waste bin at Central Bus Stand.",
                    "preferred_date": today,
                    "priority": "Critical",
                    "status": "Assigned",
                    "created_at": _dt_days_ago(1, 7),
                    "worker": w3,
                    "assigned_at": _dt_days_ago(0, 8),
                },
                {
                    "citizen": c2,
                    "dustbin": None,
                    "address": c2.address,
                    "area": "Sector 4",
                    "waste_type": "Plastic Waste",
                    "description": "Recyclable household plastic bottles and packaging.",
                    "preferred_date": today,
                    "priority": "Normal",
                    "status": "Assigned",
                    "created_at": _dt_days_ago(2, 10),
                    "worker": w2,
                    "assigned_at": _dt_days_ago(1, 14),
                },
                {
                    "citizen": c5,
                    "dustbin": None,
                    "address": c5.address,
                    "area": "North Zone",
                    "waste_type": "Paper Waste",
                    "description": "Bundled old newspapers and cardboard boxes.",
                    "preferred_date": today,
                    "priority": "Normal",
                    "status": "Assigned",
                    "created_at": _dt_days_ago(2, 12),
                    "worker": w1,
                    "assigned_at": _dt_days_ago(1, 15),
                },
                # 8-9: In Progress requests
                {
                    "citizen": None,
                    "dustbin": bin_map["BIN-104"],
                    "address": bin_map["BIN-104"].location,
                    "area": bin_map["BIN-104"].area,
                    "waste_type": bin_map["BIN-104"].waste_type,
                    "description": "High-priority e-waste bin collection at IT Park.",
                    "preferred_date": today,
                    "priority": "High",
                    "status": "In Progress",
                    "created_at": _dt_days_ago(2, 8),
                    "worker": w2,
                    "assigned_at": _dt_days_ago(1, 9),
                    "started_at": _dt_days_ago(0, 9),
                },
                {
                    "citizen": c3,
                    "dustbin": None,
                    "address": c3.address,
                    "area": "Market Square",
                    "waste_type": "General Waste",
                    "description": "Shop cleanup waste pickup.",
                    "preferred_date": today,
                    "priority": "Normal",
                    "status": "In Progress",
                    "created_at": _dt_days_ago(2, 14),
                    "worker": w3,
                    "assigned_at": _dt_days_ago(1, 11),
                    "started_at": _dt_days_ago(0, 10),
                },
                # 10-14: Completed requests across multiple months for Chart.js analytics
                {
                    "citizen": c1,
                    "dustbin": None,
                    "address": c1.address,
                    "area": "Green Park",
                    "waste_type": "Organic Waste",
                    "description": "Completed household organic collection.",
                    "preferred_date": (today - timedelta(days=5)),
                    "priority": "Normal",
                    "status": "Completed",
                    "created_at": _dt_days_ago(7, 9),
                    "worker": w1,
                    "assigned_at": _dt_days_ago(6, 9),
                    "started_at": _dt_days_ago(5, 9),
                    "completed_at": _dt_days_ago(5, 11),
                    "remarks": "Collected cleanly and segregated.",
                },
                {
                    "citizen": c2,
                    "dustbin": None,
                    "address": c2.address,
                    "area": "Sector 4",
                    "waste_type": "Paper Waste",
                    "description": "Office paper recycling pickup.",
                    "preferred_date": (today - timedelta(days=12)),
                    "priority": "Medium",
                    "status": "Completed",
                    "created_at": _dt_days_ago(14, 10),
                    "worker": w2,
                    "assigned_at": _dt_days_ago(13, 10),
                    "started_at": _dt_days_ago(12, 9),
                    "completed_at": _dt_days_ago(12, 12),
                    "remarks": "Sent to paper recycling facility.",
                },
                {
                    "citizen": None,
                    "dustbin": bin_map["BIN-109"],
                    "address": bin_map["BIN-109"].location,
                    "area": bin_map["BIN-109"].area,
                    "waste_type": bin_map["BIN-109"].waste_type,
                    "description": "Scheduled metro exit dustbin clearance.",
                    "preferred_date": (today - timedelta(days=35)),
                    "priority": "High",
                    "status": "Completed",
                    "created_at": _dt_days_ago(37, 8),
                    "worker": w1,
                    "assigned_at": _dt_days_ago(36, 9),
                    "started_at": _dt_days_ago(35, 8),
                    "completed_at": _dt_days_ago(35, 10),
                    "remarks": "Bin emptied and sanitized.",
                },
                {
                    "citizen": c4,
                    "dustbin": None,
                    "address": c4.address,
                    "area": "Phase 2",
                    "waste_type": "Plastic Waste",
                    "description": "Plastic packaging bulk pickup.",
                    "preferred_date": (today - timedelta(days=40)),
                    "priority": "Normal",
                    "status": "Completed",
                    "created_at": _dt_days_ago(42, 10),
                    "worker": w2,
                    "assigned_at": _dt_days_ago(41, 10),
                    "started_at": _dt_days_ago(40, 10),
                    "completed_at": _dt_days_ago(40, 13),
                    "remarks": "Completed on schedule.",
                },
                {
                    "citizen": c5,
                    "dustbin": None,
                    "address": c5.address,
                    "area": "North Zone",
                    "waste_type": "Electronic Waste",
                    "description": "Old battery and charger disposal.",
                    "preferred_date": (today - timedelta(days=65)),
                    "priority": "Normal",
                    "status": "Completed",
                    "created_at": _dt_days_ago(67, 11),
                    "worker": w3,
                    "assigned_at": _dt_days_ago(66, 9),
                    "started_at": _dt_days_ago(65, 9),
                    "completed_at": _dt_days_ago(65, 11),
                    "remarks": "Delivered to certified e-waste handler.",
                },
                # 15: Cancelled request
                {
                    "citizen": c1,
                    "dustbin": None,
                    "address": c1.address,
                    "area": "Green Park",
                    "waste_type": "General Waste",
                    "description": "Cancelled by citizen prior to assignment.",
                    "preferred_date": today + timedelta(days=3),
                    "priority": "Normal",
                    "status": "Cancelled",
                    "created_at": _dt_days_ago(3, 15),
                    "worker": None,
                },
            ]

            for item in requests_spec:
                citizen = item["citizen"]
                dustbin = item["dustbin"]
                req = CollectionRequest(
                    citizen_id=citizen.id if citizen else None,
                    dustbin_id=dustbin.id if dustbin else None,
                    requester_name=citizen.full_name if citizen else "System Monitor",
                    contact_number=citizen.phone if citizen else "N/A",
                    address=item["address"],
                    area=item["area"],
                    waste_type=item["waste_type"],
                    description=item["description"],
                    preferred_date=item["preferred_date"],
                    priority=item["priority"],
                    status=item["status"],
                    created_at=item["created_at"],
                    updated_at=item.get("completed_at") or item["created_at"],
                )
                db.session.add(req)
                db.session.flush()

                if item["worker"] is not None:
                    task = CollectionTask(
                        request_id=req.id,
                        worker_id=item["worker"].id,
                        assigned_at=item.get("assigned_at", item["created_at"]),
                        started_at=item.get("started_at"),
                        completed_at=item.get("completed_at"),
                        remarks=item.get("remarks"),
                    )
                    db.session.add(task)

        db.session.commit()
        print("Database seeded successfully (idempotent).")
        print("Demo Credentials (Local Testing Only):")
        print("  Admin  : admin@smartwaste.local / Admin@123")
        print("  Citizen: citizen1@smartwaste.local / Citizen@123")
        print("  Worker : worker1@smartwaste.local / Worker@123")


if __name__ == "__main__":
    seed_database()
