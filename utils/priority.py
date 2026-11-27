"""Rule-based intelligent waste collection prioritization utilities.

Note: This module implements deterministic, rule-based prioritization logic
using simulated dustbin fill levels rather than trained AI/ML models or live
IoT hardware telemetry.
"""

from datetime import datetime

WASTE_CATEGORIES = (
    "Organic Waste",
    "Plastic Waste",
    "Paper Waste",
    "Electronic Waste",
    "General Waste",
)

PRIORITY_LEVELS = ("Normal", "Medium", "High", "Critical")

PRIORITY_RANK = {
    "Critical": 4,
    "High": 3,
    "Medium": 2,
    "Normal": 1,
}

PRIORITY_BADGE_CLASS = {
    "Critical": "danger",
    "High": "warning text-dark",
    "Medium": "info text-dark",
    "Normal": "success",
}

REQUEST_STATUSES = (
    "Pending",
    "Assigned",
    "In Progress",
    "Completed",
    "Cancelled",
)

ACTIVE_REQUEST_STATUSES = ("Pending", "Assigned", "In Progress")

STATUS_BADGE_CLASS = {
    "Pending": "secondary",
    "Assigned": "primary",
    "In Progress": "warning text-dark",
    "Completed": "success",
    "Cancelled": "dark",
}

VALID_STATUS_TRANSITIONS = {
    "Pending": {"Assigned", "Cancelled"},
    "Assigned": {"In Progress"},
    "In Progress": {"Completed"},
    "Completed": set(),
    "Cancelled": set(),
}


def validate_fill_level(fill_level) -> int:
    """Validate that dustbin fill level is an integer between 0 and 100."""
    if isinstance(fill_level, bool) or fill_level is None:
        raise ValueError("Fill level must be an integer between 0 and 100.")
    try:
        value = int(fill_level)
    except (TypeError, ValueError) as exc:
        raise ValueError("Fill level must be an integer between 0 and 100.") from exc

    if isinstance(fill_level, float) and fill_level != value:
        raise ValueError("Fill level must be a whole number between 0 and 100.")

    if value < 0 or value > 100:
        raise ValueError("Fill level must be between 0 and 100.")
    return value


def calculate_priority(fill_level: int) -> str:
    """Calculate collection priority from a validated dustbin fill level (0-100).

    Priority Rules:
    - 0-49%: Normal
    - 50-79%: Medium
    - 80-94%: High
    - 95-100%: Critical
    """
    level = validate_fill_level(fill_level)
    if level >= 95:
        return "Critical"
    if level >= 80:
        return "High"
    if level >= 50:
        return "Medium"
    return "Normal"


def is_valid_transition(current_status: str, new_status: str) -> bool:
    """Return True if transitioning from current_status to new_status is allowed."""
    allowed = VALID_STATUS_TRANSITIONS.get(current_status, set())
    return new_status in allowed


def priority_sort_key(item):
    """Sort key placing highest priority first, then older items first."""
    priority = getattr(item, "priority", "Normal")
    created_at = getattr(item, "created_at", None) or datetime.max
    return (-PRIORITY_RANK.get(priority, 0), created_at)


def get_priority_badge(priority: str) -> str:
    """Return Bootstrap badge classes for a given priority level."""
    return PRIORITY_BADGE_CLASS.get(priority, "secondary")


def get_status_badge(status: str) -> str:
    """Return Bootstrap badge classes for a given collection status."""
    return STATUS_BADGE_CLASS.get(status, "secondary")
