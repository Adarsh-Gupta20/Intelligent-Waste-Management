import os
import tempfile
import unittest

from app import create_app
from config import TestConfig
from extensions import db
from models import User


class AuthTestCase(unittest.TestCase):
    """Tests for user registration, login, and role-based access control."""

    def setUp(self):
        fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)

        class TempConfig(TestConfig):
            SQLALCHEMY_DATABASE_URI = f"sqlite:///{self.db_path}"

        self.app = create_app(TempConfig)
        self.client = self.app.test_client()

        with self.app.app_context():
            admin = User(
                full_name="Test Admin",
                email="admin@test.local",
                phone="9000000001",
                address="Admin Office",
                role="admin",
                is_active=True,
            )
            admin.set_password("AdminPass123")
            worker = User(
                full_name="Test Worker",
                email="worker@test.local",
                phone="9000000002",
                address="Depot 1",
                role="worker",
                is_active=True,
            )
            worker.set_password("WorkerPass123")
            db.session.add_all([admin, worker])
            db.session.commit()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_successful_citizen_registration(self):
        resp = self.client.post(
            "/register",
            data={
                "full_name": "Alice Citizen",
                "email": "alice@test.local",
                "phone": "9876543210",
                "address": "101 Green Street",
                "password": "Password123",
                "confirm_password": "Password123",
            },
            follow_redirects=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Registration successful", resp.data)
        with self.app.app_context():
            user = User.query.filter_by(email="alice@test.local").first()
            self.assertIsNotNone(user)
            self.assertEqual(user.role, "citizen")

    def test_duplicate_email_registration_blocked(self):
        self.client.post(
            "/register",
            data={
                "full_name": "Alice Citizen",
                "email": "dup@test.local",
                "phone": "9876543210",
                "address": "101 Green Street",
                "password": "Password123",
                "confirm_password": "Password123",
            },
        )
        resp = self.client.post(
            "/register",
            data={
                "full_name": "Another Alice",
                "email": "DUP@test.local",
                "phone": "9876543211",
                "address": "202 Blue Street",
                "password": "Password123",
                "confirm_password": "Password123",
            },
            follow_redirects=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"already exists", resp.data)

    def test_valid_and_invalid_login(self):
        # Invalid password
        bad_resp = self.client.post(
            "/login",
            data={"email": "admin@test.local", "password": "WrongPassword"},
            follow_redirects=True,
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertIn(b"Invalid email address or password", bad_resp.data)

        # Valid login redirects to admin dashboard
        good_resp = self.client.post(
            "/login",
            data={"email": "admin@test.local", "password": "AdminPass123"},
            follow_redirects=True,
        )
        self.assertEqual(good_resp.status_code, 200)
        self.assertIn(b"Administrator Dashboard", good_resp.data)

    def test_role_based_access_control(self):
        # Unauthenticated access redirects to login
        anon_resp = self.client.get("/admin/dashboard")
        self.assertEqual(anon_resp.status_code, 302)
        self.assertIn("/login", anon_resp.headers["Location"])

        # Register and login as citizen
        self.client.post(
            "/register",
            data={
                "full_name": "Bob Citizen",
                "email": "bob@test.local",
                "phone": "9876543212",
                "address": "10 Park Lane",
                "password": "Password123",
                "confirm_password": "Password123",
            },
        )
        self.client.post(
            "/login",
            data={"email": "bob@test.local", "password": "Password123"},
        )
        self.assertEqual(self.client.get("/citizen/dashboard").status_code, 200)
        self.assertEqual(self.client.get("/admin/dashboard").status_code, 403)
        self.assertEqual(self.client.get("/worker/dashboard").status_code, 403)

        # Logout and login as worker
        self.client.post("/logout")
        self.client.post(
            "/login",
            data={"email": "worker@test.local", "password": "WorkerPass123"},
        )
        self.assertEqual(self.client.get("/worker/dashboard").status_code, 200)
        self.assertEqual(self.client.get("/admin/dashboard").status_code, 403)
        self.assertEqual(self.client.get("/citizen/dashboard").status_code, 403)


if __name__ == "__main__":
    unittest.main()
