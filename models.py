from datetime import datetime, timezone
from flask_login import UserMixin
from sqlalchemy.orm import validates
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db, login_manager
from utils.priority import (
    ACTIVE_REQUEST_STATUSES,
    calculate_priority,
    is_valid_transition,
    validate_fill_level,
)


def utcnow() -> datetime:
    """Return current UTC timestamp without timezone info for SQLite storage."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    """Application user supporting Citizen, Administrator, and Worker roles."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    phone = db.Column(db.String(20), nullable=False, default="")
    address = db.Column(db.String(255), nullable=False, default="")
    role = db.Column(db.String(20), nullable=False, default="citizen")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    collection_requests = db.relationship(
        "CollectionRequest",
        back_populates="citizen",
        lazy=True,
        foreign_keys="CollectionRequest.citizen_id",
    )
    assigned_tasks = db.relationship(
        "CollectionTask",
        back_populates="worker",
        lazy=True,
        foreign_keys="CollectionTask.worker_id",
    )

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def has_role(self, role_name: str) -> bool:
        return self.role == role_name

    def __repr__(self) -> str:
        return f"<User {self.email} ({self.role})>"


@login_manager.user_loader
def load_user(user_id: str):
    """Reload the user object from the user ID stored in the session."""
    if user_id is None:
        return None
    return db.session.get(User, int(user_id))


class Dustbin(db.Model):
    """Smart public dustbin with simulated fill levels and rule-based priority."""

    __tablename__ = "dustbins"

    id = db.Column(db.Integer, primary_key=True)
    bin_code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    location = db.Column(db.String(200), nullable=False)
    area = db.Column(db.String(100), nullable=False)
    waste_type = db.Column(db.String(50), nullable=False)
    fill_level = db.Column(db.Integer, nullable=False, default=0)
    last_collected_at = db.Column(db.DateTime, nullable=True)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    requests = db.relationship(
        "CollectionRequest",
        back_populates="dustbin",
        lazy=True,
        foreign_keys="CollectionRequest.dustbin_id",
    )

    @validates("fill_level")
    def _validate_fill_level(self, _key, value):
        return validate_fill_level(value)

    @property
    def priority(self) -> str:
        """Dynamically compute collection priority from the current fill level."""
        return calculate_priority(self.fill_level)

    @property
    def is_critical(self) -> bool:
        return self.fill_level >= 95

    def active_request(self):
        """Return an active collection request for this dustbin if one exists."""
        for req in self.requests:
            if req.status in ACTIVE_REQUEST_STATUSES:
                return req
        return None

    def has_active_request(self) -> bool:
        return self.active_request() is not None

    def can_delete(self) -> bool:
        """Dustbin can only be deleted when no collection requests reference it."""
        return len(self.requests) == 0

    def __repr__(self) -> str:
        return f"<Dustbin {self.bin_code} ({self.fill_level}%)>"


class CollectionRequest(db.Model):
    """Waste collection request from either a citizen or a dustbin trigger."""

    __tablename__ = "collection_requests"

    id = db.Column(db.Integer, primary_key=True)
    citizen_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    dustbin_id = db.Column(db.Integer, db.ForeignKey("dustbins.id"), nullable=True)
    requester_name = db.Column(db.String(120), nullable=True)
    contact_number = db.Column(db.String(20), nullable=True)
    address = db.Column(db.String(255), nullable=False)
    area = db.Column(db.String(100), nullable=False)
    waste_type = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    preferred_date = db.Column(db.Date, nullable=True)
    priority = db.Column(db.String(20), nullable=False, default="Normal")
    status = db.Column(db.String(20), nullable=False, default="Pending")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    citizen = db.relationship(
        "User",
        back_populates="collection_requests",
        foreign_keys=[citizen_id],
    )
    dustbin = db.relationship(
        "Dustbin",
        back_populates="requests",
        foreign_keys=[dustbin_id],
    )
    task = db.relationship(
        "CollectionTask",
        back_populates="request",
        uselist=False,
        cascade="all, delete-orphan",
    )

    @property
    def is_dustbin_request(self) -> bool:
        return self.dustbin_id is not None

    @property
    def request_type_label(self) -> str:
        if self.dustbin_id is not None and self.citizen_id is None:
            return "Dustbin Task"
        if self.dustbin_id is not None and self.citizen_id is not None:
            return "Overflow Report"
        return "Citizen Pickup"

    def can_cancel(self) -> bool:
        return self.status == "Pending"

    def transition_to(self, new_status: str) -> None:
        """Validate and apply a collection status transition."""
        if not is_valid_transition(self.status, new_status):
            raise ValueError(
                f"Invalid status transition from '{self.status}' to '{new_status}'."
            )
        self.status = new_status
        self.updated_at = utcnow()

    def __repr__(self) -> str:
        return f"<CollectionRequest #{self.id} {self.status} ({self.priority})>"


class CollectionTask(db.Model):
    """Assigned collection work item linking a CollectionRequest to a Worker."""

    __tablename__ = "collection_tasks"

    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(
        db.Integer,
        db.ForeignKey("collection_requests.id"),
        unique=True,
        nullable=False,
    )
    worker_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    assigned_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    started_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    remarks = db.Column(db.Text, nullable=True)

    request = db.relationship(
        "CollectionRequest",
        back_populates="task",
        foreign_keys=[request_id],
    )
    worker = db.relationship(
        "User",
        back_populates="assigned_tasks",
        foreign_keys=[worker_id],
    )

    def __repr__(self) -> str:
        return f"<CollectionTask #{self.id} req={self.request_id} worker={self.worker_id}>"
