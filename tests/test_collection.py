import os
import tempfile
import unittest
from datetime import date

from app import create_app
from config import TestConfig
from extensions import db
from models import CollectionRequest, CollectionTask, Dustbin, User
from routes.admin import build_analytics_data


class CollectionWorkflowTestCase(unittest.TestCase):
    """Tests for requests, task assignment, status transitions, dustbin reset, and analytics."""

    def setUp(self):
        fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)

        class TempConfig(TestConfig):
            SQLALCHEMY_DATABASE_URI = f"sqlite:///{self.db_path}"

        self.app = create_app(TempConfig)
        self.client = self.app.test_client()

        with self.app.app_context():
            admin = User(
                full_name="Admin User",
                email="admin@test.local",
                phone="9000000001",
                address="HQ",
                role="admin",
                is_active=True,
            )
            admin.set_password("Admin@123")

            citizen_a = User(
                full_name="Citizen A",
                email="citizena@test.local",
                phone="9000000002",
                address="10 Maple St",
                role="citizen",
                is_active=True,
            )
            citizen_a.set_password("Citizen@123")

            citizen_b = User(
                full_name="Citizen B",
                email="citizenb@test.local",
                phone="9000000003",
                address="20 Oak St",
                role="citizen",
                is_active=True,
            )
            citizen_b.set_password("Citizen@123")

            worker_a = User(
                full_name="Worker A",
                email="workera@test.local",
                phone="9000000004",
                address="Depot A",
                role="worker",
                is_active=True,
            )
            worker_a.set_password("Worker@123")

            worker_b = User(
                full_name="Worker B",
                email="workerb@test.local",
                phone="9000000005",
                address="Depot B",
                role="worker",
                is_active=True,
            )
            worker_b.set_password("Worker@123")

            dustbin = Dustbin(
                bin_code="BIN-900",
                location="Central Square",
                area="Zone 1",
                waste_type="Plastic Waste",
                fill_level=97,
            )

            db.session.add_all([admin, citizen_a, citizen_b, worker_a, worker_b, dustbin])
            db.session.commit()

            self.admin_id = admin.id
            self.citizen_a_id = citizen_a.id
            self.citizen_b_id = citizen_b.id
            self.worker_a_id = worker_a.id
            self.worker_b_id = worker_b.id
            self.dustbin_id = dustbin.id

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def _login(self, email, password):
        return self.client.post(
            "/login",
            data={"email": email, "password": password},
            follow_redirects=True,
        )

    def _logout(self):
        return self.client.post("/logout", follow_redirects=True)

    def test_citizen_request_creation_and_unauthorized_cancel(self):
        self._login("citizena@test.local", "Citizen@123")
        resp = self.client.post(
            "/citizen/requests/new",
            data={
                "requester_name": "Citizen A",
                "contact_number": "9000000002",
                "address": "10 Maple St",
                "area": "Zone 1",
                "waste_type": "Organic Waste",
                "preferred_date": date.today().strftime("%Y-%m-%d"),
                "description": "Household organic waste bags",
            },
            follow_redirects=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"request has been submitted", resp.data)

        with self.app.app_context():
            req = CollectionRequest.query.first()
            self.assertIsNotNone(req)
            self.assertEqual(req.status, "Pending")
            req_id = req.id

        # Citizen B must not access/cancel Citizen A's request
        self._logout()
        self._login("citizenb@test.local", "Citizen@123")
        forbidden_resp = self.client.post(f"/citizen/requests/{req_id}/cancel")
        self.assertEqual(forbidden_resp.status_code, 403)

    def test_valid_and_invalid_status_transitions_and_dustbin_reset(self):
        # Admin creates task for critical dustbin BIN-900
        self._login("admin@test.local", "Admin@123")
        resp = self.client.post(
            f"/admin/dustbins/{self.dustbin_id}/create-task",
            data={"worker_id": ""},
            follow_redirects=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Pending collection task created", resp.data)

        # Duplicate active task for same dustbin must be prevented
        dup_resp = self.client.post(
            f"/admin/dustbins/{self.dustbin_id}/create-task",
            data={"worker_id": ""},
            follow_redirects=True,
        )
        self.assertIn(b"Duplicate prevented", dup_resp.data)

        with self.app.app_context():
            self.assertEqual(CollectionRequest.query.filter_by(dustbin_id=self.dustbin_id).count(), 1)
            req = CollectionRequest.query.filter_by(dustbin_id=self.dustbin_id).first()
            self.assertEqual(req.priority, "Critical")
            # Invalid direct transition Pending -> Completed
            with self.assertRaises(ValueError):
                req.transition_to("Completed")
            req_id = req.id

        # Admin assigns request to Worker A
        assign_resp = self.client.post(
            f"/admin/requests/{req_id}/assign",
            data={"worker_id": str(self.worker_a_id)},
            follow_redirects=True,
        )
        self.assertEqual(assign_resp.status_code, 200)
        self.assertIn(b"assigned to Worker A", assign_resp.data)

        with self.app.app_context():
            req = db.session.get(CollectionRequest, req_id)
            self.assertEqual(req.status, "Assigned")
            # Invalid transition Assigned -> Cancelled
            with self.assertRaises(ValueError):
                req.transition_to("Cancelled")
            task_id = req.task.id

        # Worker B cannot start Worker A's task
        self._logout()
        self._login("workerb@test.local", "Worker@123")
        self.assertEqual(self.client.post(f"/worker/tasks/{task_id}/start").status_code, 403)

        # Worker A cannot complete before starting (Assigned -> Completed invalid)
        self._logout()
        self._login("workera@test.local", "Worker@123")
        premature = self.client.post(
            f"/worker/tasks/{task_id}/complete",
            data={"remarks": "Trying early"},
            follow_redirects=True,
        )
        self.assertIn(b"Invalid status transition", premature.data)

        # Worker A starts and completes task
        start_resp = self.client.post(
            f"/worker/tasks/{task_id}/start",
            follow_redirects=True,
        )
        self.assertIn(b"now In Progress", start_resp.data)

        done_resp = self.client.post(
            f"/worker/tasks/{task_id}/complete",
            data={"remarks": "Bin emptied completely"},
            follow_redirects=True,
        )
        self.assertIn(b"marked as Completed", done_resp.data)

        # Verify status == Completed and dustbin fill_level reset to 0
        with self.app.app_context():
            req = db.session.get(CollectionRequest, req_id)
            dustbin = db.session.get(Dustbin, self.dustbin_id)
            self.assertEqual(req.status, "Completed")
            self.assertEqual(req.task.remarks, "Bin emptied completely")
            self.assertEqual(dustbin.fill_level, 0)
            self.assertEqual(dustbin.priority, "Normal")
            self.assertIsNotNone(dustbin.last_collected_at)

    def test_dashboard_statistics_use_real_database_records(self):
        with self.app.app_context():
            r1 = CollectionRequest(
                citizen_id=self.citizen_a_id,
                address="10 Maple St",
                area="Zone 1",
                waste_type="Organic Waste",
                description="Test 1",
                preferred_date=date.today(),
                priority="Normal",
                status="Pending",
            )
            r2 = CollectionRequest(
                citizen_id=self.citizen_b_id,
                address="20 Oak St",
                area="Zone 2",
                waste_type="Electronic Waste",
                description="Test 2",
                preferred_date=date.today(),
                priority="High",
                status="Completed",
            )
            db.session.add_all([r1, r2])
            db.session.flush()
            db.session.add(CollectionTask(request_id=r2.id, worker_id=self.worker_a_id))
            db.session.commit()

            analytics = build_analytics_data()
            self.assertEqual(analytics["status_counts"]["Pending"], 1)
            self.assertEqual(analytics["status_counts"]["Completed"], 1)
            self.assertEqual(analytics["category_counts"]["Organic Waste"], 1)
            self.assertEqual(analytics["category_counts"]["Electronic Waste"], 1)
            self.assertEqual(analytics["dustbin_priority_counts"]["Critical"], 1)

        self._login("admin@test.local", "Admin@123")
        dash_resp = self.client.get("/admin/dashboard")
        self.assertEqual(dash_resp.status_code, 200)
        self.assertIn(b"Critical Dustbin Alert", dash_resp.data)

    def test_pending_cancellation_overflow_report_and_csv_export(self):
        # Citizen A cancels own pending request
        self._login("citizena@test.local", "Citizen@123")
        self.client.post(
            "/citizen/requests/new",
            data={
                "requester_name": "Citizen A",
                "contact_number": "9000000002",
                "address": "10 Maple St",
                "area": "Zone 1",
                "waste_type": "Paper Waste",
                "preferred_date": date.today().strftime("%Y-%m-%d"),
                "description": "Old newspapers",
            },
        )
        with self.app.app_context():
            req = CollectionRequest.query.first()
            req_id = req.id

        cancel_resp = self.client.post(
            f"/citizen/requests/{req_id}/cancel",
            follow_redirects=True,
        )
        self.assertEqual(cancel_resp.status_code, 200)
        self.assertIn(b"has been cancelled", cancel_resp.data)

        # Citizen A reports overflowing dustbin BIN-900
        report_resp = self.client.post(
            "/citizen/report-dustbin",
            data={
                "dustbin_id": str(self.dustbin_id),
                "description": "Plastic waste overflowing around Central Square bin.",
            },
            follow_redirects=True,
        )
        self.assertEqual(report_resp.status_code, 200)
        self.assertIn(b"Overflow report submitted", report_resp.data)

        # Duplicate report for same dustbin is prevented
        dup_report = self.client.post(
            "/citizen/report-dustbin",
            data={
                "dustbin_id": str(self.dustbin_id),
                "description": "Second report for same bin.",
            },
            follow_redirects=True,
        )
        self.assertIn(b"active collection request already exists", dup_report.data)

        # Admin cannot delete dustbin referenced by requests, and can export CSV
        self._logout()
        self._login("admin@test.local", "Admin@123")
        del_resp = self.client.post(
            f"/admin/dustbins/{self.dustbin_id}/delete",
            follow_redirects=True,
        )
        self.assertIn(b"referenced by existing collection requests", del_resp.data)

        csv_resp = self.client.get("/admin/reports/export")
        self.assertEqual(csv_resp.status_code, 200)
        self.assertEqual(csv_resp.mimetype, "text/csv")
        self.assertIn(b"BIN-900", csv_resp.data)


if __name__ == "__main__":
    unittest.main()
