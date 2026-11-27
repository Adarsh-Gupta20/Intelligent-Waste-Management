import os
import tempfile
import unittest
from datetime import datetime, timedelta

from app import create_app
from config import TestConfig
from extensions import db
from models import CollectionRequest, Dustbin
from utils.priority import calculate_priority, priority_sort_key, validate_fill_level


class PriorityTestCase(unittest.TestCase):
    """Tests for rule-based priority calculation and fill level validation."""

    def setUp(self):
        fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)

        class TempConfig(TestConfig):
            SQLALCHEMY_DATABASE_URI = f"sqlite:///{self.db_path}"

        self.app = create_app(TempConfig)

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_priority_thresholds(self):
        self.assertEqual(calculate_priority(0), "Normal")
        self.assertEqual(calculate_priority(49), "Normal")
        self.assertEqual(calculate_priority(50), "Medium")
        self.assertEqual(calculate_priority(79), "Medium")
        self.assertEqual(calculate_priority(80), "High")
        self.assertEqual(calculate_priority(94), "High")
        self.assertEqual(calculate_priority(95), "Critical")
        self.assertEqual(calculate_priority(100), "Critical")

    def test_invalid_fill_levels_rejected(self):
        for invalid in (-1, 101, None, "abc", True, 55.5):
            with self.assertRaises(ValueError):
                validate_fill_level(invalid)
            with self.assertRaises(ValueError):
                calculate_priority(invalid)

        with self.app.app_context():
            with self.assertRaises(ValueError):
                Dustbin(
                    bin_code="BIN-ERR",
                    location="Test Loc",
                    area="Test Area",
                    waste_type="General Waste",
                    fill_level=150,
                )

    def test_priority_queue_ordering(self):
        base = datetime(2026, 1, 1, 10, 0, 0)
        r_normal_old = CollectionRequest(
            address="A", area="Z1", waste_type="General Waste", priority="Normal", created_at=base
        )
        r_high_new = CollectionRequest(
            address="B", area="Z1", waste_type="General Waste", priority="High", created_at=base + timedelta(hours=3)
        )
        r_high_old = CollectionRequest(
            address="C", area="Z1", waste_type="General Waste", priority="High", created_at=base + timedelta(hours=1)
        )
        r_critical = CollectionRequest(
            address="D", area="Z1", waste_type="General Waste", priority="Critical", created_at=base + timedelta(hours=5)
        )
        ordered = sorted(
            [r_normal_old, r_high_new, r_high_old, r_critical],
            key=priority_sort_key,
        )
        self.assertEqual([r.address for r in ordered], ["D", "C", "B", "A"])


if __name__ == "__main__":
    unittest.main()
