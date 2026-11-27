from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from extensions import db
from models import CollectionTask, utcnow
from utils.decorators import role_required
from utils.priority import priority_sort_key

worker_bp = Blueprint("worker", __name__, url_prefix="/worker")


def _get_worker_tasks():
    """Return active tasks (priority ordered) and completed tasks for current worker."""
    tasks = CollectionTask.query.filter_by(worker_id=current_user.id).all()
    active_tasks = [
        t for t in tasks if t.request and t.request.status in ("Assigned", "In Progress")
    ]
    completed_tasks = [
        t for t in tasks if t.request and t.request.status == "Completed"
    ]

    active_tasks.sort(key=lambda t: priority_sort_key(t.request))
    completed_tasks.sort(
        key=lambda t: t.completed_at or t.assigned_at,
        reverse=True,
    )
    return active_tasks, completed_tasks


@worker_bp.route("/dashboard")
@role_required("worker")
def dashboard():
    active_tasks, completed_tasks = _get_worker_tasks()
    stats = {
        "assigned": sum(1 for t in active_tasks if t.request.status == "Assigned"),
        "in_progress": sum(1 for t in active_tasks if t.request.status == "In Progress"),
        "completed": len(completed_tasks),
        "total": len(active_tasks) + len(completed_tasks),
    }

    return render_template(
        "worker/dashboard.html",
        stats=stats,
        active_tasks=active_tasks,
        recent_completed=completed_tasks[:5],
    )


@worker_bp.route("/tasks")
@role_required("worker")
def tasks_list():
    active_tasks, completed_tasks = _get_worker_tasks()
    return render_template(
        "worker/tasks.html",
        active_tasks=active_tasks,
        completed_tasks=completed_tasks,
    )


@worker_bp.route("/tasks/<int:task_id>/start", methods=["POST"])
@role_required("worker")
def start_task(task_id: int):
    task = db.session.get(CollectionTask, task_id)
    if task is None:
        abort(404)

    if task.worker_id != current_user.id:
        abort(403)

    try:
        task.request.transition_to("In Progress")
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(request.referrer or url_for("worker.tasks_list"))

    task.started_at = utcnow()
    db.session.commit()
    flash(f"Task #{task.id} (Request #{task.request_id}) is now In Progress.", "success")
    return redirect(request.referrer or url_for("worker.tasks_list"))


@worker_bp.route("/tasks/<int:task_id>/complete", methods=["POST"])
@role_required("worker")
def complete_task(task_id: int):
    task = db.session.get(CollectionTask, task_id)
    if task is None:
        abort(404)

    if task.worker_id != current_user.id:
        abort(403)

    remarks = request.form.get("remarks", "").strip()
    try:
        task.request.transition_to("Completed")
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(request.referrer or url_for("worker.tasks_list"))

    now = utcnow()
    task.completed_at = now
    if remarks:
        task.remarks = remarks

    # Reset dustbin fill level to 0% after its collection task is completed
    if task.request.dustbin is not None:
        task.request.dustbin.fill_level = 0
        task.request.dustbin.last_collected_at = now
        task.request.dustbin.updated_at = now

    db.session.commit()
    flash(f"Task #{task.id} marked as Completed!", "success")
    return redirect(request.referrer or url_for("worker.tasks_list"))
